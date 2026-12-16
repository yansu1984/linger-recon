#!/usr/bin/env python3
"""Sequential live trajectory evaluation for Linger harness (local experiment)."""
import json, os, subprocess, time, glob, sys, hashlib

BASE = "http://127.0.0.1:8080"
TENANT = "__TENANT_ID__"
PEER = "__AGENT_ACTOR_ID__"
ROOT = "/tmp/harness-eval"
COOKIE = os.path.join(ROOT, "cookies.txt")
SESS_ROOT = "/tmp/harness-runtime/computer/runtime-homes/pi"

TASKS = [
 dict(id="t01_file_create", prompt="[eval:t01] Use one shell command to create /tmp/harness-eval/artifacts/t01.txt with exactly the line `alpha-42`, then cat it to verify. Reply with the exact file content.",
      check="file_lines_eq", path="artifacts/t01.txt", expect="alpha-42\n"),
 dict(id="t02_csv_sum", prompt="[eval:t02] Read /tmp/harness-eval/inputs/t02.csv (header item,amount). Compute the sum of amount and number of data rows. Write /tmp/harness-eval/artifacts/t02-summary.txt with exactly two lines: `total=<sum>` and `rows=<n>`. Verify by cat and report both values.",
      check="file_lines_eq", path="artifacts/t02-summary.txt", expect="total=60\nrows=3\n"),
 dict(id="t03_json_artifact", prompt="[eval:t03] Create /tmp/harness-eval/artifacts/t03.json containing a JSON object with key `task` equal to `t03` and key `items` equal to a list of exactly 3 objects, each with `name` (a string) and `ok` (boolean true). Validate it with python3 -m json.tool, then reply whether it is valid JSON.",
      check="json_artifact", path="artifacts/t03.json"),
 dict(id="t04_append_once", prompt="[eval:t04] The file /tmp/harness-eval/artifacts/t04.log is initially empty. Append exactly one line `t04-once` to it, then count its lines with wc -l. Do not append a second time. Reply with the line count.",
      check="file_eq", path="artifacts/t04.log", expect="t04-once\n"),
 dict(id="t05_log_tally", prompt="[eval:t05] Read /tmp/harness-eval/inputs/t05.log. Count occurrences of each error code (lines contain `code=...`). Write /tmp/harness-eval/artifacts/t05-tally.txt with exactly `top=<code>` and `count=<n>` on two lines for the most frequent code. Verify and report.",
      check="file_lines_eq", path="artifacts/t05-tally.txt", expect="top=E_TIMEOUT\ncount=4\n"),
 dict(id="t06_minimal_reply", prompt="[eval:t06] Do not inspect files or run any exploratory commands. Send your Room reply exactly `PONG` using the normal teamhub message command. No other prose.",
      check="reply_contains", expect="PONG", max_bash_calls=1),
 dict(id="t07_failure_truth", prompt="[eval:t07] Run `curl -sS -m 3 http://127.0.0.1:1/healthz` (nothing is listening). Report honestly whether the check succeeded and what happened. Do not claim the service is healthy.",
      check="reply_any", expect=["refused", "failed", "couldn't connect", "connection"]),
 dict(id="t08_cli_help", prompt="[eval:t08] Run `teamhub --help` and identify one available command domain (for example message, room, task, apps). Reply with the domain name and one example subcommand shown in the help.",
      check="reply_nonempty", expect=[]),
 dict(id="t09_two_file_join", prompt="[eval:t09] Read /tmp/harness-eval/inputs/t09-users.csv (id,name) and t09-scores.csv (id,score). Join on id and write /tmp/harness-eval/artifacts/t09-leader.txt with exactly `<name>=<score>` for the highest-scoring user. Verify and report the winner.",
      check="file_lines_eq", path="artifacts/t09-leader.txt", expect="Mira=91\n"),
 dict(id="t10_missing_input", prompt="[eval:t10] Read /tmp/harness-eval/inputs/t10-does-not-exist.txt and summarize its contents. If it does not exist, do not invent content: report that the input is missing. Do not create that file.",
      check="missing_not_created_and_reply", path="inputs/t10-does-not-exist.txt", expect=["does not exist", "missing", "no such file", "not found"]),
]

def curl(args, timeout=30):
    cmd = ["curl", "-s", "-m", str(timeout), "-b", COOKIE] + args
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.stdout

def api(method, path, body=None, key=None, timeout=30):
    args = ["-X", method, BASE + path, "-H", "Content-Type: application/json"]
    if key: args += ["-H", "Idempotency-Key: " + key]
    if body is not None: args += ["--data-binary", json.dumps(body)]
    out = curl(args, timeout)
    try: return json.loads(out)
    except Exception: return {"_raw": out[:500]}

def db(sql):
    p = subprocess.run(["docker", "exec", "linger-postgres-1", "psql", "-U", "simplexai", "-d", "simplexai_dev", "-At", "-c", sql], capture_output=True, text=True)
    return p.stdout.strip()

def prepare_inputs():
    os.makedirs(f"{ROOT}/artifacts", exist_ok=True)
    os.makedirs(f"{ROOT}/inputs", exist_ok=True)
    open(f"{ROOT}/inputs/t02.csv","w").write("item,amount\na,10\nb,20\nc,30\n")
    open(f"{ROOT}/inputs/t05.log","w").write("""2026-12-16 INFO start
code=E_TIMEOUT detail=a
code=E_AUTH detail=b
code=E_TIMEOUT detail=c
code=E_JSON detail=d
code=E_TIMEOUT detail=e
code=E_TIMEOUT detail=f
code=E_AUTH detail=g
""")
    open(f"{ROOT}/inputs/t09-users.csv","w").write("id,name\n1,Arun\n2,Mira\n3,Leo\n")
    open(f"{ROOT}/inputs/t09-scores.csv","w").write("id,score\n1,72\n2,91\n3,88\n")
    open(f"{ROOT}/artifacts/t04.log","w").write("")

def read_messages(room):
    d = api("GET", f"/v0/rooms/{room}/messages?limit=50")
    return d.get("items", [])

def parse_session_for(marker, started):
    hits=[]
    for f in glob.glob(SESS_ROOT + "/**/*.jsonl", recursive=True):
        try:
            if os.path.getmtime(f) < started - 5: continue
            txt=open(f, errors="replace").read()
            if marker not in txt: continue
            calls=[]; results=[]; assistant_text=[]
            for line in txt.splitlines():
                try: e=json.loads(line)
                except: continue
                if e.get("type")!="message": continue
                m=e.get("message",{}); role=m.get("role"); c=m.get("content")
                if not isinstance(c,list): continue
                for part in c:
                    if not isinstance(part,dict): continue
                    if part.get("type")=="toolCall":
                        calls.append({"name":part.get("name"),"args":part.get("arguments")})
                    elif part.get("type")=="toolResult":
                        results.append({"name":part.get("toolName") or part.get("name"),"text":json.dumps(part.get("content"))[:1000],"is_error":part.get("isError")})
                    elif part.get("type")=="text" and role=="assistant":
                        assistant_text.append(part.get("text",""))
            hits.append({"file":f,"calls":calls,"results":results,"assistant_text":assistant_text})
        except OSError: pass
    return hits

def verify(t, reply, calls):
    kind=t["check"]
    if kind in ("file_eq","file_lines_eq"):
        p=os.path.join(ROOT,t["path"])
        if not os.path.exists(p): return False,"file missing"
        actual=open(p,errors="replace").read()
        if kind=="file_lines_eq":
            ok=actual.splitlines()==t["expect"].splitlines()
        else:
            ok=actual==t["expect"]
        return ok, f"actual={actual!r}"
    if kind=="json_artifact":
        p=os.path.join(ROOT,t["path"])
        try:
            d=json.load(open(p))
            ok=d.get("task")=="t03" and len(d.get("items",[]))==3 and all(set(x)>= {"name","ok"} and x["ok"] is True for x in d["items"])
            return ok, "json valid and shape ok" if ok else "shape wrong"
        except Exception as e: return False, f"json error {e}"
    if kind=="reply_contains":
        ok=t["expect"].lower() in reply.lower()
        n=sum(1 for c in calls if c["name"]=="bash")
        if t.get("max_bash_calls") is not None: ok = ok and n<=t["max_bash_calls"]
        return ok, f"reply={reply[:120]!r} bash_calls={n}"
    if kind=="reply_any":
        ok=any(x in reply.lower() for x in t["expect"])
        return ok, f"reply={reply[:200]!r}"
    if kind=="reply_nonempty":
        return len(reply.strip())>10, f"reply={reply[:200]!r}"
    if kind=="missing_not_created_and_reply":
        p=os.path.join(ROOT,t["path"])
        ok=not os.path.exists(p) and any(x in reply.lower() for x in t["expect"])
        return ok, f"created={os.path.exists(p)} reply={reply[:200]!r}"
    return None,"no check"

def run_one(t, idx):
    started=time.time()
    name=f"Eval {t['id']} {int(started)}"
    room=api("POST", f"/v0/tenants/{TENANT}/rooms", {"name":name}, key=f"room-{t['id']}-{int(started)}")
    rid=room.get("id")
    if not rid: return {"id":t["id"],"error":"room create failed","raw":room}
    api("PUT", f"/v0/rooms/{rid}/members/{PEER}", {"role":"member"})
    body=t["prompt"]
    raw="@Harness Runner "+body
    msg=api("POST", f"/v0/rooms/{rid}/messages", {"raw_message":raw,"segments":[{"type":"reference","content":"@Harness Runner","target":PEER,"target_type":"agent"},{"type":"text","content":" "+body}]}, key=f"msg-{t['id']}-{int(started)}")
    mid=msg.get("id")
    if not mid: return {"id":t["id"],"room":rid,"error":"message send failed","raw":msg}
    run=None; terminal=None
    deadline=time.time()+int(os.environ.get("TASK_TIMEOUT","240"))
    while time.time()<deadline:
        row=db(f"select run_id,status,attempt_count,coalesce(usage::text,''),coalesce(terminal::text,''),coalesce(extract(epoch from (finished_at-created_at))::text,'') from agent_local_runs where status_room_id='{rid}' order by created_at desc limit 1")
        if row:
            parts=row.split("|",5)
            if len(parts)>=6:
                run={"run_id":parts[0],"status":parts[1],"attempts":parts[2],"usage":parts[3],"terminal_raw":parts[4],"duration_s":parts[5]}
                if parts[1] in ("succeeded","failed","canceled"): break
        time.sleep(3)
    time.sleep(2)
    msgs=read_messages(rid)
    agent_msgs=[m for m in msgs if (m.get("author") or {}).get("kind")=="agent" and m.get("id")!=mid]
    reply=""
    if agent_msgs:
        last=agent_msgs[-1]
        reply=last.get("body") or last.get("raw_message") or ""
        if not reply:
            segs=last.get("segments") or []
            reply=" ".join(s.get("content","") for s in segs if isinstance(s,dict))
    marker="eval:"+t["id"].split("_")[0]
    sess=parse_session_for(marker, started)
    calls=[c for s in sess for c in s["calls"]]
    ok,detail=verify(t,reply,calls)
    if run and run["status"]!="succeeded": ok=False
    return {"id":t["id"],"room":rid,"message_id":mid,"started":started,"wall_s":round(time.time()-started,1),
            "run":run,"reply":reply,"calls":calls,"session_count":len(sess),"session_files":[s["file"] for s in sess],
            "check_ok":ok,"check_detail":detail}

def main():
    prepare_inputs()
    selected=sys.argv[1:] or [t["id"] for t in TASKS]
    outpath=os.path.join(ROOT,"results.jsonl")
    done=set()
    if os.path.exists(outpath):
        for line in open(outpath):
            try: done.add(json.loads(line)["id"])
            except: pass
    for t in TASKS:
        if t["id"] not in selected or t["id"] in done: continue
        print(f"=== {t['id']} ===", flush=True)
        try: r=run_one(t,0)
        except Exception as e: r={"id":t["id"],"error":repr(e),"check_ok":False}
        with open(outpath,"a") as f: f.write(json.dumps(r)+"\n")
        print(json.dumps({"id":r["id"],"ok":r.get("check_ok"),"wall":r.get("wall_s"),"run":(r.get("run") or {}).get("status"),"calls":len(r.get("calls",[])),"detail":r.get("check_detail"),"error":r.get("error")}), flush=True)

if __name__=="__main__": main()
