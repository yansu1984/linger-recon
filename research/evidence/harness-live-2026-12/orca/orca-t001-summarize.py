#!/usr/bin/env python3
"""Create an ID-free aggregate from orca-t001 raw JSONL."""
import collections
import json
import os
import re

RAW = "/tmp/harness-eval/orca-t001-results.jsonl"
OUT = "/tmp/harness-eval/orca-t001-summary.json"
FORBIDDEN = re.compile(r"(?:room|message|actor|tenant|computer|local-run)_[0-9a-f-]{12,}|[0-9a-f]{32}")

rows = []
for line in open(RAW, encoding="utf-8"):
    try:
        row = json.loads(line)
    except Exception:
        continue
    if row.get("room_id") or row.get("error"):
        rows.append(row)

cases = []
for row in rows:
    run = row.get("run") or {}
    commands = [
        re.sub(r"(?:message|room|actor|local-run)_[A-Za-z0-9-]+", "<id>",
               str((call.get("args") or {}).get("command", "")))[:500]
        for call in (row.get("calls") or [])
        if isinstance((call.get("args") or {}).get("command", ""), str)
        and "teamhub" in str((call.get("args") or {}).get("command", ""))
    ]
    detailed_ops = []
    for command in commands:
        patterns = [
            (r"\bteamhub\s+message\s+(?:read|list|history|search|show|get)\b", "message_read"),
            (r"\bteamhub\s+apps\s+search\b", "apps_search"),
            (r"\bteamhub\s+apps\s+list\b", "apps_list"),
            (r"\bteamhub\s+apps\s+connect\b", "apps_connect"),
            (r"\bteamhub\s+task\s+create\b(?=.*--help)", "task_create_help"),
            (r"\bteamhub\s+task\s+create\b(?!.*--help)", "task_create_execute"),
            (r"\bteamhub\s+gmail\b", "gmail_domain"),
        ]
        for pattern, op in patterns:
            if re.search(pattern, command) and op not in detailed_ops:
                detailed_ops.append(op)
    expected_specific_op = {
        "message": "message_read",
        "apps": "apps_search",
        "task": "task_create_help",
    }.get(row.get("expect")) if row.get("kind") == "cli" else None
    cases.append({
        "id": row.get("id"),
        "kind": row.get("kind"),
        "expected": row.get("expect"),
        "hit": row.get("hit"),
        "first_tool": row.get("first_tool"),
        "first_work_tool": row.get("first_work_tool"),
        "first_skill_read": row.get("first_skill_read"),
        "first_work_skill_read": row.get("first_work_skill_read"),
        "skill_reads": row.get("skill_reads") or [],
        "cli_ops": row.get("cli_ops") or [],
        "cli_domains": row.get("cli_domains") or [],
        "status": run.get("status"),
        "db_duration_s": run.get("db_duration_s"),
        "wall_s": row.get("wall_s"),
        "attempts": run.get("attempts"),
        "message_retries": row.get("message_retries"),
        "cancel_requested": row.get("cancel_requested"),
        "cancel_after_send_s": row.get("cancel_after_send_s"),
        "timed_out": row.get("timed_out"),
        "call_count": row.get("call_count"),
        "session_found": bool(row.get("session_file")),
        "session_markers_verified": bool(
            row.get("session_file") and row.get("room_id") and row.get("message_id")
            and os.path.isfile(row["session_file"])
            and row["room_id"] in open(row["session_file"], errors="replace").read()
            and row["message_id"] in open(row["session_file"], errors="replace").read()
        ),
        "detailed_ops": detailed_ops,
        "expected_specific_op": expected_specific_op,
        "expected_specific_op_hit": (
            expected_specific_op in detailed_ops
        ) if expected_specific_op else None,
        "actual_commands_sanitized": commands,
        "error": row.get("error"),
    })

valid = [c for c in cases if isinstance(c.get("hit"), bool)]
groups = collections.defaultdict(list)
for case in valid:
    groups[case["kind"]].append(case)

def group_summary(items):
    return {
        "n": len(items),
        "hits": sum(bool(c["hit"]) for c in items),
        "misses": [c["id"] for c in items if not c["hit"]],
        "first_work_skill_hits": sum(c.get("first_work_skill_read") == c.get("expected") for c in items if c["kind"] == "skill"),
        "status_counts": dict(collections.Counter(str(c.get("status")) for c in items)),
        "retries": sum(bool(c.get("message_retries")) for c in items),
        "timeouts": sum(bool(c.get("timed_out")) for c in items),
        "canceled_after_target_or_safety": sum(bool(c.get("cancel_requested")) for c in items),
    }

first_tool_counts = dict(collections.Counter(str(c.get("first_tool")) for c in valid))
first_work_tool_counts = dict(collections.Counter(str(c.get("first_work_tool")) for c in valid))
skill_sequence = {c["id"]: c["skill_reads"] for c in valid if c["skill_reads"]}
cli_sequence = {c["id"]: c["cli_ops"] for c in valid if c["cli_ops"]}
status_counts = dict(collections.Counter(str(c.get("status")) for c in valid))
durations = [c["db_duration_s"] for c in valid if isinstance(c.get("db_duration_s"), (int, float))]
summary = {
    "schema": "orca-t001-sanitized-v1",
    "model": "local qwen4-35ba3b",
    "runtime": "Pi 1.5.2; same reused Router Agent; one fresh Room per case",
    "commit": "f314461d",
    "valid_n": len(valid),
    "group_counts": {key: group_summary(items) for key, items in sorted(groups.items())},
    "overall_hits": sum(c["hit"] for c in valid),
    "cli_specific_operation_hits": sum(c["expected_specific_op_hit"] is True for c in valid if c["kind"] == "cli"),
    "cli_specific_operation_n": sum(c["kind"] == "cli" for c in valid),
    "sessions_found": sum(c["session_found"] for c in valid),
    "sessions_markers_verified": sum(c["session_markers_verified"] for c in valid),
    "first_tool_counts": first_tool_counts,
    "first_work_tool_counts": first_work_tool_counts,
    "status_counts": status_counts,
    "message_retry_cases": [c["id"] for c in valid if c.get("message_retries")],
    "timeout_cases": [c["id"] for c in valid if c.get("timed_out")],
    "duration_db_s": {"min": min(durations), "median": sorted(durations)[len(durations)//2], "max": max(durations)} if durations else None,
    "skill_reads_by_case": skill_sequence,
    "cli_ops_by_case": cli_sequence,
    "cases": cases,
    "limitations": [
        "Single model, single Agent configuration, one trial per prompt; small non-random sample.",
        "Skill positives were canceled after observed selection, so only routing and pre-cancel behavior are measured, not artifact quality or task completion.",
        "Emoji/progress message CLI calls are excluded from substantive work and from message-domain hits; message_read is required for the message case.",
        "Session attribution requires Room and message markers in the Pi JSONL; missing traces are explicit misses/invalid rather than verbal claims.",
    ],
}
text = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
leaks = sorted(set(FORBIDDEN.findall(text)))
if leaks:
    raise SystemExit(f"refusing to write possible identifiers: {leaks[:3]}")
with open(OUT, "w", encoding="utf-8") as f:
    f.write(text)
print(json.dumps({k: summary[k] for k in ("valid_n", "overall_hits", "group_counts", "first_tool_counts", "first_work_tool_counts", "status_counts", "message_retry_cases", "timeout_cases")}, ensure_ascii=False, indent=2))
print("wrote", OUT)
