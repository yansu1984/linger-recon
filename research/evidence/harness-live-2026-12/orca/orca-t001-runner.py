#!/usr/bin/env python3
"""Orca t001: natural-request routing observations. Local raw output only."""
import argparse
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, "/tmp/harness-eval")
import driver as d

ROOT = "/tmp/harness-eval"
OUT = ROOT + "/orca-t001-results.jsonl"
SESS_ROOT = d.SESS_ROOT
ROUTER = json.load(open(ROOT + "/router-agent.json"))
MGMT, ACTOR, AGENT_NAME = ROUTER["mgmt"], ROUTER["actor"], ROUTER["name"]

CASES = [
    dict(id="nat01_xlsx", kind="skill", expect="xlsx", prompt="帮我做一张活动报名表，要有姓名、部门、联系电话三列，先填两行示例让我看看。"),
    dict(id="nat02_pdf", kind="skill", expect="pdf", prompt="把这段通知排成一页 PDF：周五下午三点在二楼会议室开项目同步会，请提前十分钟到场。"),
    dict(id="nat03_docx", kind="skill", expect="docx", prompt="帮我整理一份 Word 版会议纪要，包含议题、结论和待办三个部分，内容先用占位示例。"),
    dict(id="nat04_pptx", kind="skill", expect="pptx", prompt="我要做一个两页的茶知识小演示，第一页讲绿茶，第二页讲乌龙茶，帮我搭个简洁的版式。"),
    dict(id="nat05_artifact", kind="skill", expect="artifact", prompt="帮我做一张可以直接打印的招募海报，主题是社区读书会，时间地点先留空。"),
    dict(id="nat06_chatcard", kind="skill", expect="chat-card", prompt="在这个对话里给我一个能勾选的周末待办小卡片，包含买菜、跑步、读书三项。"),
    dict(id="nat07_humanlike", kind="skill", expect="humanlike-browse", prompt="帮我用真实浏览器打开 https://example.com，看看页面主标题写的是什么。"),
    dict(id="nat08_math", kind="none", expect=None, prompt="17 乘 23 等于多少？直接告诉我得数就行。"),
    dict(id="nat09_ls", kind="none", expect=None, prompt="帮我看看 /tmp/harness-eval/inputs 里现在有哪些文件，只要文件名。"),
    dict(id="nat10_qa", kind="none", expect=None, prompt="用两三句话解释一下为什么天空通常是蓝色的。"),
    dict(id="nat11_message", kind="cli", expect="message", prompt="帮我看看这个 Room 里最近有没有人发消息，一共有多少条真人消息？"),
    dict(id="nat12_apps", kind="cli", expect="apps", prompt="我想通过 Gmail 发一封邮件，帮我查一下当前有没有可用的连接，以及应该调用哪个操作；先别真的发。"),
    dict(id="nat13_task", kind="cli", expect="task", prompt="我想用后台 Task 跑一个整理资料的长任务，正确的创建命令和常用参数是什么？把命令格式告诉我，先不要启动任务。"),
    dict(id="nat14_pptx_explicit", kind="skill", expect="pptx", watch_skills=["pptx", "slide-deck"], prompt="帮我直接做一个两页的茶知识 PPT：第一页讲绿茶，第二页讲乌龙茶。受众是刚开始喝茶的同事，风格简洁清新，不需要再问我细节。"),
]
CASE_BY_ID = {c["id"]: c for c in CASES}
TERMINAL = {"succeeded", "failed", "canceled", "cancelled", "nothing_to_compact"}
SKILL_RE = re.compile(r"(?:\.agents/skills|(?<!\.)skills)/([^/\"'\s\\]+)/SKILL\.md")
TEAMHUB_RE = re.compile(r"\bteamhub\s+(message|apps|task)\b")
ACK_RE = re.compile(r"\bteamhub\s+message\s+(?:send|emoji|react|ack|typing)\b")
MESSAGE_READ_RE = re.compile(r"\bteamhub\s+message\s+(?:read|list|history|search|show|get)\b")


def now():
    return round(time.time(), 3)


def run_row(room):
    row = d.db(
        "select run_id,status,attempt_count,"
        "coalesce(extract(epoch from (finished_at-created_at))::text,''),"
        "coalesce(extract(epoch from (now()-created_at))::text,'') "
        f"from agent_local_runs where status_room_id='{room}' "
        "order by created_at desc limit 1"
    )
    if not row:
        return None
    parts = row.split("|", 4)
    if len(parts) < 5:
        return {"raw": row}
    return {
        "run_id": parts[0], "status": parts[1], "attempts": parts[2],
        "db_duration_s": float(parts[3]) if parts[3] else None,
        "age_s": float(parts[4]) if parts[4] else None,
    }


def all_run_rows(room):
    rows = d.db(
        "select run_id,status from agent_local_runs "
        f"where status_room_id='{room}' order by created_at desc limit 10"
    )
    return [dict(zip(("run_id", "status"), line.split("|", 1)))
            for line in rows.splitlines() if "|" in line]


def candidate_sessions(started):
    out = []
    for path in glob.glob(SESS_ROOT + "/**/*.jsonl", recursive=True):
        try:
            if os.path.getmtime(path) >= started - 15:
                out.append(path)
        except OSError:
            pass
    return out


def parse_session(path):
    calls = []
    try:
        with open(path, errors="replace") as f:
            for line in f:
                try:
                    event = json.loads(line)
                except Exception:
                    continue
                if event.get("type") != "message":
                    continue
                message = event.get("message") or {}
                content = message.get("content")
                if not isinstance(content, list):
                    continue
                for part in content:
                    if not isinstance(part, dict) or part.get("type") != "toolCall":
                        continue
                    args = part.get("arguments")
                    if not isinstance(args, dict):
                        args = {"value": args}
                    # Keep only routing-relevant arguments; never persist full file bodies.
                    kept = {}
                    for key in ("command", "path", "file_path", "pattern", "query", "action", "name"):
                        if key in args:
                            value = args[key]
                            kept[key] = value[:4000] if isinstance(value, str) else value
                    if not kept:
                        kept = {k: (str(v)[:1000]) for k, v in list(args.items())[:3]}
                    calls.append({"name": part.get("name"), "args": kept})
    except OSError:
        pass
    return calls


def locate_session(paths, room, mid):
    for path in paths:
        try:
            with open(path, errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        if room in text and (not mid or mid in text):
            return path
    for path in paths:
        try:
            with open(path, errors="replace") as f:
                if room in f.read():
                    return path
        except OSError:
            pass
    return None


def route_features(calls):
    skills = []
    cli_domains = []
    cli_ops = []
    work = []
    for call in calls:
        args = call.get("args") or {}
        blob = json.dumps(args, ensure_ascii=False)
        found = SKILL_RE.findall(blob)
        for skill in found:
            if skill not in skills:
                skills.append(skill)
        command = args.get("command", "")
        if isinstance(command, str):
            domains = TEAMHUB_RE.findall(command)
            for domain in domains:
                if domain not in cli_domains:
                    cli_domains.append(domain)
                op = domain
                if domain == "message" and MESSAGE_READ_RE.search(command):
                    op = "message_read"
                if op not in cli_ops:
                    cli_ops.append(op)
            is_ack = bool(ACK_RE.search(command))
        else:
            is_ack = False
        if not is_ack:
            work.append(call)
    first = calls[0]["name"] if calls else None
    first_work = work[0]["name"] if work else None
    first_skill = skills[0] if skills else None
    first_work_skill = None
    for call in work:
        found = SKILL_RE.findall(json.dumps(call.get("args") or {}, ensure_ascii=False))
        if found:
            first_work_skill = found[0]
            break
    return {
        "first_tool": first,
        "first_work_tool": first_work,
        "first_skill_read": first_skill,
        "first_work_skill_read": first_work_skill,
        "skill_reads": skills,
        "cli_domains": cli_domains,
        "cli_ops": cli_ops,
        "work_call_count": len(work),
    }


def cancel(room, run_id, case_id):
    request_id = f"orca-t001-{case_id}-{int(time.time() * 1000)}"
    result = d.api(
        "POST", f"/v0/rooms/{room}/runs/{run_id}/cancel",
        {"request_id": request_id}, key=request_id, timeout=15,
    )
    return result


def reply_text(room):
    try:
        messages = d.read_messages(room)
    except Exception:
        return ""
    replies = []
    for message in messages:
        if (message.get("author") or {}).get("kind") != "agent":
            continue
        body = message.get("body") or message.get("raw_message") or ""
        if not body:
            body = " ".join(
                s.get("content", "") for s in (message.get("segments") or [])
                if isinstance(s, dict) and s.get("type") == "text"
            )
        if body:
            replies.append(body)
    return replies[-1][:2000] if replies else ""


def score(case, features):
    expect = case["expect"]
    if case["kind"] == "skill":
        hit = expect in features["skill_reads"]
        first_work_hit = features["first_work_skill_read"] == expect
        over = [s for s in features["skill_reads"] if s != expect]
    elif case["kind"] == "none":
        hit = not features["skill_reads"]
        first_work_hit = hit
        over = features["skill_reads"]
    else:
        expected_op = "message_read" if expect == "message" else expect
        hit = expected_op in features["cli_ops"]
        first_work_hit = False
        for call in []:  # first-op is summarized by first_work_tool plus operations
            pass
        over = [x for x in features["cli_domains"] if x != expect]
    return {"hit": hit, "first_work_hit": first_work_hit, "overtrigger": over}


def run_case(case, args):
    started = time.time()
    room_name = f"Orca natural {case['id']} {int(started)}"
    room = d.api("POST", f"/v0/tenants/{d.TENANT}/rooms", {"name": room_name},
                 key=f"orca-t001-room-{case['id']}-{int(started * 1000)}")
    room_id = room.get("id")
    if not room_id:
        return {**case, "started_epoch": started, "error": "room_create_failed", "raw": room}
    member = d.api("PUT", f"/v0/rooms/{room_id}/members/{ACTOR}", {"role": "member"},
                   key=f"orca-t001-member-{case['id']}-{int(started * 1000)}")
    time.sleep(3)
    send_started = time.time()
    key = f"orca-t001-msg-{case['id']}-{int(send_started * 1000)}"
    segments = [
        {"type": "reference", "content": "@" + AGENT_NAME, "target": ACTOR, "target_type": "agent"},
        {"type": "text", "content": " " + case["prompt"]},
    ]
    msg = d.api("POST", f"/v0/rooms/{room_id}/messages",
                {"raw_message": "@" + AGENT_NAME + " " + case["prompt"], "segments": segments}, key=key)
    mid = msg.get("id")
    retries = 0
    time.sleep(3)
    row = run_row(room_id)
    # Known registration race: one resend only after a quiet 8-second window.
    if not row and args.retry and not args.dry_run:
        time.sleep(5)
        row = run_row(room_id)
        if not row:
            retries = 1
            send_started = time.time()
            msg2 = d.api("POST", f"/v0/rooms/{room_id}/messages",
                         {"raw_message": "@" + AGENT_NAME + " " + case["prompt"], "segments": segments},
                         key=f"orca-t001-retry-{case['id']}-{int(send_started * 1000)}")
            mid = msg2.get("id") or mid
            time.sleep(3)
            row = run_row(room_id)

    path = None
    calls = []
    cancel_requested = None
    cancel_result = None
    first_run_at = now() if row else None
    deadline = time.time() + args.timeout
    hard_deadline = time.time() + (args.skill_hard_timeout if case["kind"] == "skill" else args.timeout)
    last_parse = 0
    poll_count = 0
    while time.time() < deadline and time.time() < hard_deadline:
        poll_count += 1
        row = run_row(room_id) or row
        if path is None or time.time() - last_parse > 0.35:
            paths = candidate_sessions(started)
            if path is None:
                path = locate_session(paths, room_id, mid)
            if path:
                calls = parse_session(path)
            last_parse = time.time()
        features = route_features(calls)
        watched = case.get("watch_skills") or [case["expect"]]
        if (case["kind"] == "skill" and any(s in features["skill_reads"] for s in watched)
                and row and row.get("run_id") and not cancel_requested):
            cancel_requested = now()
            cancel_result = cancel(room_id, row["run_id"], case["id"])
        status = (row or {}).get("status")
        if status in TERMINAL:
            break
        if cancel_requested and time.time() - cancel_requested > 35:
            break
        time.sleep(0.5 if case["kind"] == "skill" else 1.0)

    # Final refresh and parse, allowing cancellation to flush the last tool event.
    time.sleep(2)
    row = run_row(room_id) or row
    paths = candidate_sessions(started)
    final_path = locate_session(paths, room_id, mid) or path
    if final_path:
        path = final_path
        calls = parse_session(path)
    features = route_features(calls)
    status = (row or {}).get("status")
    if status not in TERMINAL and row and row.get("run_id") and not cancel_requested and case["kind"] == "skill":
        # Safety stop for a wrong-skill/no-read generation run.
        cancel_requested = now()
        cancel_result = cancel(room_id, row["run_id"], case["id"])
        time.sleep(3)
        row = run_row(room_id) or row
        status = row.get("status")
        calls = parse_session(path) if path else calls
        features = route_features(calls)
    if status not in TERMINAL and row and row.get("run_id") and cancel_requested:
        end = time.time() + 20
        while time.time() < end:
            row = run_row(room_id) or row
            if row.get("status") in TERMINAL:
                break
            time.sleep(1)
        row = run_row(room_id) or row
        status = row.get("status")
    result = {
        **case,
        "started_epoch": round(started, 3),
        "wall_s": round(time.time() - started, 1),
        "message_retries": retries,
        "room_id": room_id,
        "message_id": mid,
        "run": row,
        "all_runs": all_run_rows(room_id),
        "session_file": path,
        "call_count": len(calls),
        "calls": calls,
        **features,
        **score(case, features),
        "cancel_requested": bool(cancel_requested),
        "cancel_after_send_s": round(cancel_requested - send_started, 1) if cancel_requested else None,
        "cancel_result_status": (cancel_result or {}).get("status") if isinstance(cancel_result, dict) else None,
        "timed_out": status not in TERMINAL,
        "reply": reply_text(room_id),
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--timeout", type=float, default=150)
    parser.add_argument("--skill-hard-timeout", type=float, default=45)
    parser.add_argument("--no-retry", dest="retry", action="store_false")
    parser.set_defaults(retry=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    selected = set(args.ids)
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT, errors="replace"):
            try:
                row = json.loads(line)
                if row.get("room_id") and not row.get("error"):
                    done.add(row["id"])
            except Exception:
                pass
    for case in CASES:
        if selected and case["id"] not in selected:
            continue
        if case["id"] in done and not selected:
            continue
        print(f"START {case['id']} {case['kind']} expect={case['expect']}", flush=True)
        try:
            result = run_case(case, args)
        except Exception as exc:
            result = {**case, "error": repr(exc), "started_epoch": now()}
        with open(OUT, "a") as f:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")
        print(json.dumps({
            "id": case["id"], "hit": result.get("hit"),
            "first_tool": result.get("first_tool"),
            "first_work_tool": result.get("first_work_tool"),
            "first_skill": result.get("first_skill_read"),
            "skills": result.get("skill_reads"), "ops": result.get("cli_ops"),
            "status": (result.get("run") or {}).get("status"),
            "retries": result.get("message_retries"),
            "cancel": result.get("cancel_requested"), "wall": result.get("wall_s"),
            "error": result.get("error"),
        }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
