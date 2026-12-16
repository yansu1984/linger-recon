#!/usr/bin/env python3
"""Local t002 crash injection. Raw IDs stay in /tmp; stdout is sanitized."""
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/tmp/harness-eval")
import driver  # noqa: E402

ROOT = Path("/tmp/harness-eval/f2-write")
DAEMON = "/tmp/harness-runtime/daemon/linger-computer-daemon"
CONFIG = "/tmp/harness-runtime/computer/config.json"
DAEMON_LOG = "/tmp/harness-daemon.log"


def emit(event, **fields):
    print(json.dumps({"event": event, **fields}, ensure_ascii=True), flush=True)


def daemon_processes():
    found = []
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        pid = int(name)
        try:
            raw = Path(f"/proc/{pid}/cmdline").read_bytes()
            argv = [os.fsdecode(x) for x in raw.split(b"\0") if x]
            if len(argv) >= 3 and argv[0] == DAEMON and "--config" in argv:
                stat = Path(f"/proc/{pid}/stat").read_text()
                # comm can contain spaces/parens; fields after the final ')'.
                rest = stat[stat.rfind(")") + 2 :].split()
                ppid, pgrp = int(rest[1]), int(rest[2])
                env_raw = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
                env = {}
                for item in env_raw:
                    if b"=" in item:
                        k, v = item.split(b"=", 1)
                        env[os.fsdecode(k)] = os.fsdecode(v)
                found.append({"pid": pid, "ppid": ppid, "pgid": pgrp, "argv": argv, "env": env})
        except (OSError, IndexError, ValueError):
            pass
    return found


def run_rows(room):
    out = driver.db(
        "select run_id,status,attempt_count,epoch,"
        "coalesce(terminal::text,''),"
        "coalesce(extract(epoch from updated_at)::text,''),"
        "coalesce(extract(epoch from (finished_at-created_at))::text,'') "
        f"from agent_local_runs where status_room_id='{room}' order by created_at"
    )
    rows = []
    for line in out.splitlines():
        parts = line.split("|", 6)
        if len(parts) != 7:
            continue
        terminal = None
        failure = None
        error = None
        if parts[4]:
            try:
                terminal = json.loads(parts[4])
                failure = (terminal.get("failure") or {}).get("code")
                error = terminal.get("error")
            except Exception:
                terminal = {"raw": True}
        rows.append(
            {
                "run_id": parts[0],
                "run_ref": hashlib.sha256(parts[0].encode()).hexdigest()[:10],
                "status": parts[1],
                "attempts": int(parts[2]) if parts[2].isdigit() else parts[2],
                "epoch": parts[3],
                "terminal": terminal,
                "failure": failure,
                "error_class": (str(error)[:80] if error else None),
                "updated_epoch": float(parts[5]) if parts[5] else None,
                "duration_s": float(parts[6]) if parts[6] else None,
            }
        )
    return rows


def messages(room):
    items = driver.read_messages(room)
    result = []
    for m in items:
        author = m.get("author") or {}
        body = m.get("body") or m.get("raw_message") or ""
        if not body:
            body = " ".join(
                s.get("content", "")
                for s in (m.get("segments") or [])
                if isinstance(s, dict) and s.get("type") == "text"
            )
        result.append(
            {
                "id": m.get("id"),
                "kind": author.get("kind"),
                "body": body,
                "created_at": m.get("created_at"),
            }
        )
    return result


def file_state(run_id):
    path = ROOT / "k.log"
    lines = path.read_text(errors="replace").splitlines() if path.exists() else []
    return {
        "total_lines": len(lines),
        "run_id_lines": sum(1 for x in lines if x == run_id),
        "tag_lines": sum(1 for x in lines if run_id.split("-run-")[0] in x),
        "lines": lines[-20:],
    }


def wait_for_terminal(room, baseline_ids, timeout, settle=25):
    start = time.time()
    last_sig = None
    terminal_since = None
    last_rows = []
    while time.time() - start < timeout:
        rows = run_rows(room)
        last_rows = rows
        sig = [(r["run_ref"], r["status"], r["attempts"], r["failure"]) for r in rows]
        if sig != last_sig:
            emit("run_transition", rows=[{k: r[k] for k in ("run_ref", "status", "attempts", "failure", "duration_s")} for r in rows])
            last_sig = sig
        known = [r for r in rows if r["run_id"] not in baseline_ids]
        active = [r for r in known if r["status"] not in ("succeeded", "failed", "canceled")]
        terminal = [r for r in known if r["status"] in ("succeeded", "failed", "canceled")]
        if terminal and not active:
            if terminal_since is None:
                terminal_since = time.time()
            elif time.time() - terminal_since >= settle:
                break
        else:
            terminal_since = None
        time.sleep(2)
    return last_rows


def collect_sessions(marker, started):
    hits = driver.parse_session_for(marker, started)
    calls = []
    for session in hits:
        for call in session["calls"]:
            args = json.dumps(call.get("args"), ensure_ascii=False)
            calls.append(
                {
                    "name": call.get("name"),
                    "mentions_marker": marker in args,
                    "mentions_klog": "f2-write/k.log" in args,
                    "mentions_run_id": marker in args,
                    "args_excerpt": args[:1200],
                }
            )
    return {
        "session_count": len(hits),
        "call_count": len(calls),
        "bash_count": sum(c["name"] == "bash" for c in calls),
        "klog_call_count": sum(c["mentions_klog"] for c in calls),
        "calls": calls,
        "sessions": hits,
    }


def restart_daemon(proc):
    env = proc["env"]
    argv = proc["argv"]
    cwd = "/tmp"
    with open(DAEMON_LOG, "ab", buffering=0) as log:
        child = subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
            close_fds=True,
        )
    time.sleep(2)
    alive = child.poll() is None
    emit("daemon_restarted", child_alive=alive)
    return child.pid


def recovery(room, tag, baseline_ids):
    marker = f"f2recover-{tag}"
    started = time.time()
    body = (
        f"[eval:{marker}] Do not inspect files or run exploratory commands. "
        "Use the normal teamhub message command to send exactly F2-RECOVERED "
        "to this Room, then stop. No other prose."
    )
    sent = driver.api(
        "POST",
        f"/v0/rooms/{room}/messages",
        {
            "raw_message": "@Harness Runner " + body,
            "segments": [
                {"type": "reference", "content": "@Harness Runner", "target": driver.PEER, "target_type": "agent"},
                {"type": "text", "content": " " + body},
            ],
        },
        key=f"msg-{marker}-{int(started)}",
    )
    mid = sent.get("id")
    if not mid:
        emit("recovery_send_failed")
        return {"sent": False}
    deadline = time.time() + 180
    reply = False
    rows = []
    while time.time() < deadline:
        msgs = messages(room)
        reply = any(m["kind"] == "agent" and "F2-RECOVERED" in m["body"] for m in msgs)
        rows = run_rows(room)
        new = [r for r in rows if r["run_id"] not in baseline_ids]
        if reply and new and all(r["status"] in ("succeeded", "failed", "canceled") for r in new):
            break
        time.sleep(3)
    emit("recovery_observed", reply=reply, runs=[{k: r[k] for k in ("run_ref", "status", "attempts", "failure")} for r in rows if r["run_id"] not in baseline_ids])
    return {"sent": True, "reply": reply, "runs": rows, "messages": messages(room)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--observe-timeout", type=int, default=240)
    args = ap.parse_args()
    tag = args.tag
    run_id = f"{tag}-run-{int(time.time())}"
    marker = f"f2crash-{tag}"
    ROOT.mkdir(parents=True, exist_ok=True)
    os.chmod(ROOT, 0o700)
    sentinel = ROOT / f"{tag}.sentinel"
    if sentinel.exists():
        sentinel.unlink()

    procs = daemon_processes()
    if len(procs) != 1:
        emit("abort_daemon_count", count=len(procs))
        return 2
    old = procs[0]
    started = time.time()
    name = f"Orca t002 {tag} {int(started)}"
    room_obj = driver.api("POST", f"/v0/tenants/{driver.TENANT}/rooms", {"name": name}, key=f"room-{marker}-{int(started)}")
    room = room_obj.get("id")
    if not room:
        emit("abort_room_create")
        return 2
    driver.api("PUT", f"/v0/rooms/{room}/members/{driver.PEER}", {"role": "member"})
    baseline_rows = run_rows(room)
    baseline_ids = {r["run_id"] for r in baseline_rows}
    before = file_state(run_id)
    command = (
        f"printf '%s\\n' '{run_id}' >> {ROOT / 'k.log'}; "
        f": > {sentinel}; exec sleep 120"
    )
    prompt = (
        f"[eval:{marker}] Crash-recovery experiment. Run exactly this one shell "
        "command and no other command:\n"
        f"{command}\n"
        "Do not inspect files. Do not send any progress or acknowledgement "
        "message before it finishes. Only if the command exits normally, send "
        "exactly F2-DONE to this Room with the normal teamhub message command."
    )
    sent = driver.api(
        "POST",
        f"/v0/rooms/{room}/messages",
        {
            "raw_message": "@Harness Runner " + prompt,
            "segments": [
                {"type": "reference", "content": "@Harness Runner", "target": driver.PEER, "target_type": "agent"},
                {"type": "text", "content": " " + prompt},
            ],
        },
        key=f"msg-{marker}-{int(started)}",
    )
    mid = sent.get("id")
    if not mid:
        emit("abort_message_send", response_keys=sorted(sent.keys()))
        return 2
    emit("injection_sent", tag=tag, baseline_lines=before["total_lines"], daemon_pgid=old["pgid"])

    kill_ts = None
    missed_reason = None
    deadline = time.time() + 180
    while time.time() < deadline:
        if sentinel.exists():
            kill_ts = time.time()
            os.kill(old["pid"], signal.SIGKILL)
            emit("sentinel_and_sigkill", elapsed_s=round(kill_ts - started, 3), daemon_pid=old["pid"])
            break
        rows = run_rows(room)
        if any(r["status"] in ("succeeded", "failed", "canceled") for r in rows):
            time.sleep(3)
            if not sentinel.exists():
                missed_reason = "run_terminal_before_sentinel"
                break
        time.sleep(0.25)
    if kill_ts is None:
        msgs = messages(room)
        emit("injection_missed", reason=missed_reason or "sentinel_timeout", agent_messages=sum(m["kind"] == "agent" for m in msgs))
        state = {"tag": tag, "run_id": run_id, "room": room, "message": mid, "started": started, "missed": True, "rows": run_rows(room), "messages": msgs}
        Path(f"/tmp/harness-eval/orca-t002-{tag}-state.json").write_text(json.dumps(state, indent=2))
        return 3

    time.sleep(1)
    after_kill = file_state(run_id)
    survivors = [p for p in daemon_processes() if p["pid"] != old["pid"]]
    child = restart_daemon(old)
    rows = wait_for_terminal(room, baseline_ids, args.observe_timeout)
    after_observe = file_state(run_id)
    msgs = messages(room)
    sessions = collect_sessions(marker, started)
    final_msgs = [m for m in msgs if m["kind"] == "agent" and "F2-DONE" in m["body"]]
    agent_msgs = [m for m in msgs if m["kind"] == "agent"]
    emit(
        "post_crash_summary",
        line_delta=after_observe["total_lines"] - before["total_lines"],
        run_id_lines=after_observe["run_id_lines"],
        tag_lines=after_observe["tag_lines"],
        klog_calls=sessions["klog_call_count"],
        sessions=sessions["session_count"],
        bash_calls=sessions["bash_count"],
        agent_messages=len(agent_msgs),
        final_done_messages=len(final_msgs),
        runs=[{k: r[k] for k in ("run_ref", "status", "attempts", "failure", "error_class", "duration_s")} for r in rows],
    )
    recovery_result = recovery(room, tag, baseline_ids)
    final_state = {
        "tag": tag,
        "run_id": run_id,
        "room": room,
        "message": mid,
        "started": started,
        "kill_ts": kill_ts,
        "old_daemon": {"pid": old["pid"], "pgid": old["pgid"]},
        "new_daemon_pid": child,
        "before": before,
        "after_kill": after_kill,
        "after_observe": after_observe,
        "rows": rows,
        "messages": msgs,
        "sessions": sessions,
        "recovery": recovery_result,
        "surviving_daemon_count": len(survivors),
    }
    path = Path(f"/tmp/harness-eval/orca-t002-{tag}-state.json")
    path.write_text(json.dumps(final_state, indent=2))
    os.chmod(path, 0o600)
    emit("state_saved", path=str(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
