#!/usr/bin/env python3
"""Independent-judge cross scoring for the LoCoMo benchmark answers.

Re-scores each answer with a judge model DIFFERENT from the answering model,
holding the rubric CONSTANT (verbatim AMB GENEROUS_LOCOMO from judge.ts).
This is a clean control-variable design: rubric fixed, only judge model changed.
The result is emitted as a SECOND score (``correct_independent``); the original
``correct`` score is never overwritten.

Why this exists
---------------
The product-3rounds run used gpt-5.6-luna for BOTH answering and judging
(judge homogeneity). A same-model rerun flipped 71.4% -> 57.1%, and the
flipped case was convicted-26:39 — evidence of LLM-as-judge nondeterminism.
Cross scoring separates "how well it answered" from "how the judge felt".

Known limitation (must travel with the data)
--------------------------------------------
qwen3.8-27b is independent of the ANSWERING model (gpt-5.6-luna), but it also
GENERATED the reused prepared state (commit a35e409, qwen3.8-27b). So the
memory content under evaluation was produced by the same model family as the
judge. This is a milder form of self-evaluation bias. Record it; do not hide it.

Usage:
    python3 independent_judge.py --limit 3 --dry-run
    python3 independent_judge.py --out /tmp/independent-judgment.jsonl
    python3 independent_judge.py --inject-ndjson /tmp/langfuse-final.ndjson \
        --out-ndjson /tmp/langfuse-with-independent.ndjson
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_ENDPOINT = "http://127.0.0.1:30000/v1"
DEFAULT_MODEL = "qwen3.8-27b"
DEFAULT_KEY = "dummy"
DEFAULT_RUNS_DIR = Path(
    "/home/yansu/workspace/github/linger/apps/node-services/.local/memory-benchmark/runs"
)

# Verbatim from apps/node-services/scripts/memory-benchmark/judge.ts
# (AMB protocol amb-8ea4c837+longmemeval-abstention-9e0b455f).
# IMPORTANT: we hold the rubric CONSTANT and change only the judge model.
# An earlier draft used the cloud pilot's Chinese rubric, which lacks the
# "be generous with your grading" clause — that would mix two variables
# (rubric + model) into the agreement number and break the control-variable
# discipline. Do not swap this back without re-labelling the result.
GENEROUS_LOCOMO = """Your task is to label an answer to a question as 'CORRECT' or 'WRONG'. You will be given the following data:
    (1) a question (posed by one user to another user),
    (2) a 'gold' (ground truth) answer,
    (3) a generated answer
which you will score as CORRECT/WRONG.

The point of the question is to ask about something one user should know about the other user based on their prior conversations.
The gold answer will usually be a concise and short answer that includes the referenced topic, for example:
Question: Do you remember what I got the last time I went to Hawaii?
Gold answer: A shell necklace
The generated answer might be much longer, but you should be generous with your grading - as long as it touches on the same topic as the gold answer, it should be counted as CORRECT.

For time related questions, the gold answer will be a specific date, month, year, etc. The generated answer might be much longer or use relative time references (like "last Tuesday" or "next month"), but you should be generous with your grading - as long as it refers to the same date or time period as the gold answer, it should be counted as CORRECT. Even if the format differs (e.g., "May 7th" vs "7 May"), consider it CORRECT if it's the same date.
There's an edge case where the actual answer can't be found in the data and in that case the gold answer will say so (e.g. 'You did not mention this information.'); if the generated answer says that it cannot be answered or it doesn't know all the details, it should be counted as CORRECT.

Question: {question}
Gold answer: {gold}
Generated answer: {answer}
First, provide a short (one sentence) explanation of your reasoning. Short reasoning is preferred.
If it's correct, set correct=true.

Return ONLY a JSON object with this shape: {{"correct": true/false, "reason": "one sentence"}}"""


def call_judge(
    question: str,
    gold: str,
    response: str,
    endpoint: str,
    model: str,
    key: str,
    retries: int = 3,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": GENEROUS_LOCOMO.format(
            question=question, gold=gold, answer=response)}],
        "temperature": 0,
        "max_tokens": 1024,  # reasoning tokens are charged separately on SGLang
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        endpoint.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
        method="POST",
    )
    last_error = ""
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            message = data["choices"][0]["message"]
            text = (message.get("content") or "").strip()
            verdict = None
            reason = ""
            try:
                parsed = json.loads(text)
                raw_verdict = parsed.get("correct")
                if isinstance(raw_verdict, bool):
                    verdict = raw_verdict
                elif isinstance(raw_verdict, str):
                    verdict = raw_verdict.strip().lower() in {"true", "yes", "correct"}
                reason = str(parsed.get("reason") or "")
            except (ValueError, TypeError):
                # Fallback for a judge that ignores response_format.
                low = text.lower()
                if low.startswith("correct") or '"correct": true' in low:
                    verdict = True
                elif low.startswith("wrong") or '"correct": false' in low:
                    verdict = False
                reason = text[:120]
            return {
                "verdict": verdict,
                "raw": text,
                "reason": reason,
                "usage": data.get("usage"),
                "error": "",
            }
        except Exception as exc:  # noqa: BLE001 - record the failure verbatim
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
    return {"verdict": None, "raw": "", "reason": "", "usage": None, "error": last_error}


def collect_answers(runs_dir: Path, run_name: str) -> list[dict[str, Any]]:
    pattern = str(runs_dir / run_name / "answers" / "**" / "*.json")
    rows: list[dict[str, Any]] = []
    for path in sorted(glob.glob(pattern, recursive=True)):
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        record = data.get("record") or {}
        rows.append({
            "source_file": str(path),
            "case_id": data.get("case_id"),
            "arm": data.get("arm"),
            "eval_round": data.get("round"),
            "type": data.get("type"),
            "unanswerable": data.get("unanswerable"),
            "question": data.get("question"),
            "gold": data.get("gold"),
            "response": record.get("answer"),
            "original_correct": (data.get("judgment") or {}).get("correct"),
            "original_judge_model": (data.get("judgment") or {}).get("judge_model"),
            "original_reason": (data.get("judgment") or {}).get("reason"),
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    ap.add_argument("--run", default="product-3rounds")
    ap.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--key", default=DEFAULT_KEY)
    ap.add_argument("--limit", type=int, default=0, help="Only score first N rows (smoke test).")
    ap.add_argument("--dry-run", action="store_true", help="Print the first prompt, call no model.")
    ap.add_argument("--out", type=Path, help="Write per-case results as JSONL.")
    ap.add_argument("--from-judgments", type=Path, help="Reuse an existing judgment JSONL instead of calling the model again.")
    ap.add_argument("--inject-ndjson", type=Path, help="Langfuse NDJSON to enrich with a second score.")
    ap.add_argument("--out-ndjson", type=Path, help="Destination for enriched NDJSON.")
    args = ap.parse_args()

    rows = collect_answers(args.runs_dir, args.run)
    if not rows:
        print(f"no answers found in {args.runs_dir / args.run}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(GENEROUS_LOCOMO.format(
            question=str(rows[0]["question"])[:200],
            gold=str(rows[0]["gold"])[:200],
            answer=str(rows[0]["response"])[:300],
        ))
        return 0

    if args.limit:
        rows = rows[: args.limit]

    if args.from_judgments:
        results = [json.loads(line) for line in args.from_judgments.read_text(encoding="utf-8").splitlines() if line.strip()]
        agree = sum(1 for r in results if r.get("relation") == "AGREE")
        disagree = sum(1 for r in results if r.get("relation") == "DISAGREE")
        invalid = sum(1 for r in results if r.get("relation") == "INVALID")
        print(f"reusing {len(results)} judgments from {args.from_judgments} (no model calls)", file=sys.stderr)
    else:
        print(f"scoring {len(rows)} answers with {args.model} (endpoint {args.endpoint})", file=sys.stderr)
        results = []
        agree = disagree = invalid = 0
        for i, row in enumerate(rows, 1):
            judged = call_judge(
                str(row["question"] or ""),
                str(row["gold"] or ""),
                str(row["response"] or ""),
                args.endpoint,
                args.model,
                args.key,
            )
            original = row["original_correct"]
            independent = judged["verdict"]
            if independent is None:
                invalid += 1
                relation = "INVALID"
            elif original is None:
                relation = "NO_ORIGINAL"
            elif original == independent:
                agree += 1
                relation = "AGREE"
            else:
                disagree += 1
                relation = "DISAGREE"
            results.append({**row, **judged, "independent_correct": independent, "relation": relation})
            print(f"[{i}/{len(rows)}] {row['case_id']} arm={row['arm']} r={row['eval_round']} "
                  f"orig={original} indep={independent} {relation}", file=sys.stderr)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"written: {args.out}", file=sys.stderr)

    if args.inject_ndjson:
        if not args.out_ndjson:
            print("--inject-ndjson requires --out-ndjson", file=sys.stderr)
            return 1
        from datetime import datetime, timezone
        from parse_benchmark_to_langfuse import deterministic_id, iso  # local import

        by_case: dict[tuple[str, str, int], dict[str, Any]] = {}
        for r in results:
            by_case[(str(r["case_id"]), str(r["arm"]), int(r["eval_round"] or 0))] = r

        # Pass 1: collect trace metadata, then copy all events verbatim.
        traces: dict[str, dict[str, Any]] = {}
        src_lines = [line for line in args.inject_ndjson.read_text(encoding="utf-8").splitlines() if line.strip()]
        for line in src_lines:
            event = json.loads(line)
            if event.get("type") == "trace-create":
                traces[event["body"]["id"]] = event["body"].get("metadata") or {}
        args.out_ndjson.parent.mkdir(parents=True, exist_ok=True)
        with args.out_ndjson.open("w", encoding="utf-8") as dst:
            dst.write("\n".join(src_lines) + "\n")

        # Pass 2: append a SECOND score per trace. Original `correct` is untouched.
        stamp = iso(datetime.now(timezone.utc))
        new_events: list[dict[str, Any]] = []
        injected = 0
        for trace_id, meta in traces.items():
            key = (str(meta.get("case_id")), str(meta.get("arm")), int(meta.get("eval_round") or 0))
            r = by_case.get(key)
            if not r or r.get("independent_correct") is None:
                continue
            new_events.append({
                "id": deterministic_id("independent", key[0], key[1], key[2], "evt-score"),
                "type": "score-create",
                "timestamp": stamp,
                "body": {
                    "id": deterministic_id("independent", key[0], key[1], key[2], "score"),
                    "traceId": trace_id,
                    "name": "correct_independent",
                    "value": 1 if r["independent_correct"] else 0,
                    "dataType": "BOOLEAN",
                    "comment": f"judge={args.model}; {r.get('reason', '')}",
                },
            })
            injected += 1
        with args.out_ndjson.open("a", encoding="utf-8") as dst:
            for event in new_events:
                dst.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
        print(f"injected {injected} independent scores -> {args.out_ndjson}", file=sys.stderr)

    total = agree + disagree + invalid
    print(f"=== agreement: {agree}/{total} ({agree / total * 100:.1f}%) | "
          f"disagree={disagree} invalid={invalid} ===", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
