#!/usr/bin/env python3
"""Map Linger memory-benchmark answer JSONs into Langfuse-shaped events.

Design decisions (see 2026-12-03 Langfuse integration note):

- Read-only on the benchmark output: we parse the structured JSON that
  ``scripts/memory-benchmark/run.ts`` already produces. We never modify the
  harness or the agent under test, so the observation adds no latency, no
  memory overhead, and no attribution error.
- One answer JSON -> one Trace. Under it: one Generation (the answering LLM)
  and one Span per tool_call (retrieval steps). The judge verdict becomes a
  Score on the Trace.
- ``arm`` / ``round`` / ``type`` / model are emitted as BOTH metadata and
  tags. Tags are what make the Langfuse dashboard groupable by arm/model;
  without them the dashboard is just a log viewer.
- IDs are deterministic (uuid5 over run+case+arm+round+role), so re-parsing
  the same data is idempotent and replayable.
- No external dependencies. Output is NDJSON, one event per line, in the
  Langfuse SDK ingestion event shape (``type`` + ``body``). Push-time
  endpoint adaptation is deliberately left to a separate step: older
  self-hosted servers accept POST /api/public/ingestion; newer ones require
  OTLP or the official SDK. Keeping the IR stable avoids coupling the
  evidence artifact to a server version.

Usage:
    python3 parse_benchmark_to_langfuse.py --check
    python3 parse_benchmark_to_langfuse.py \
        --runs-dir /home/yansu/workspace/github/linger/apps/node-services/.local/memory-benchmark/runs \
        --runs product-3rounds,skip1 \
        --out /tmp/langfuse-events.ndjson
    python3 parse_benchmark_to_langfuse.py --out /tmp/events.ndjson --include-judge-detail
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

DEFAULT_RUNS_DIR = Path(
    "/home/yansu/workspace/github/linger/apps/node-services/.local/memory-benchmark/runs"
)
NAMESPACE = uuid.UUID("6f2a4c1e-9b3d-4f8a-8e21-0c5d7a9f1b42")

# Only arms that exist in answer.ts: none/search/product/wiki/memory-md.
KNOWN_ARMS = {"none", "search", "product", "wiki", "memory-md"}


def deterministic_id(*parts: object) -> str:
    return str(uuid.uuid5(NAMESPACE, "|".join(str(p) for p in parts)))


def iso(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def run_base_time(run_dir: Path, run_name: str) -> datetime:
    """Stable anchor for a run. Use manifest timestamp if present, else mtime."""
    manifest = run_dir / "manifest.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for key in ("createdAt", "created_at", "timestamp", "startedAt", "started_at"):
                value = data.get(key)
                if isinstance(value, str) and value:
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
                    return parsed
        except (OSError, ValueError, TypeError):
            pass
    return datetime.fromtimestamp(run_dir.stat().st_mtime, tz=timezone.utc)


def iter_answer_files(runs_dir: Path, run_names: Iterable[str] | None) -> Iterable[tuple[str, Path, Path]]:
    """Yield (run_name, run_dir, file_path) for every answer JSON."""
    if run_names:
        candidates = [(name, runs_dir / name) for name in run_names]
    else:
        candidates = [
            (p.name, p) for p in sorted(runs_dir.iterdir()) if p.is_dir()
        ]
    for name, run_dir in candidates:
        answers_dir = run_dir / "answers"
        if not answers_dir.is_dir():
            continue
        for path in sorted(glob.glob(str(answers_dir / "**" / "*.json"), recursive=True)):
            yield name, run_dir, Path(path)


def load_answer(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    required = {"case_id", "arm", "round", "question", "gold", "record", "judgment"}
    if not isinstance(data, dict) or not required.issubset(data):
        return None
    return data


def tags_for(answer: dict[str, Any], run_name: str, judge_model: str) -> list[str]:
    record = answer.get("record") or {}
    return [
        f"run:{run_name}",
        f"arm:{answer.get('arm', 'unknown')}",
        f"eval_round:{answer.get('round', 0)}",
        f"type:{answer.get('type', '?')}",
        f"model:{record.get('requested_model', 'unknown')}",
        f"judge:{judge_model or 'unknown'}",
        f"unanswerable:{bool(answer.get('unanswerable'))}",
    ]


def build_events(
    run_name: str,
    run_dir: Path,
    path: Path,
    answer: dict[str, Any],
    index: int,
    include_judge_detail: bool,
) -> list[dict[str, Any]]:
    base = run_base_time(run_dir, run_name) + timedelta(seconds=index)
    case_id = str(answer.get("case_id", "unknown"))
    arm = str(answer.get("arm", "unknown"))
    round_no = int(answer.get("round", 0) or 0)
    record = answer.get("record") or {}
    judgment = answer.get("judgment") or {}

    trace_id = deterministic_id(run_name, case_id, arm, round_no, "trace")
    generation_id = deterministic_id(run_name, case_id, arm, round_no, "generation")

    seconds = float(record.get("seconds", 0) or 0)
    start = base
    end = base + timedelta(seconds=seconds) if seconds > 0 else base

    requested_model = record.get("requested_model") or ""
    judge_model = judgment.get("judge_model") or ""
    usage = record.get("usage") or {}
    prompt_tokens = int(usage.get("prompt", 0) or 0)
    completion_tokens = int(usage.get("completion", 0) or 0)
    n_rounds = int(record.get("rounds", 0) or 0)
    tool_calls = record.get("tool_calls") or []

    metadata: dict[str, Any] = {
        "case_id": case_id,
        "arm": arm,
        "round": round_no,
        "eval_round": round_no,
        "type": answer.get("type"),
        "unanswerable": bool(answer.get("unanswerable")),
        "question_type": answer.get("type"),
        "agent_rounds": n_rounds,
        "agent_seconds": seconds,
        "requested_model": requested_model,
        "response_models": record.get("response_models", []),
        "judge_model": judge_model,
        "judge_reason": judgment.get("reason") if include_judge_detail else None,
        "source_commit": (answer.get("source") or {}).get("commit"),
        "benchmark_run": run_name,
        "answer_file": str(path),
    }
    if arm not in KNOWN_ARMS:
        metadata["unknown_arm"] = True

    events: list[dict[str, Any]] = []

    # 1. Trace: one answered question.
    events.append(
        {
            "id": deterministic_id(run_name, case_id, arm, round_no, "evt-trace"),
            "type": "trace-create",
            "timestamp": iso(base),
            "body": {
                "id": trace_id,
                "name": "locomo-answer",
                "timestamp": iso(base),
                "input": {"question": answer.get("question")},
                "output": record.get("answer"),
                "metadata": metadata,
                "tags": tags_for(answer, run_name, judge_model),
            },
        }
    )

    # 2. Generation: the answering LLM call.
    gen_input = {
        "messages": [
            {"role": "user", "content": answer.get("question")}
        ],
        "note": (
            "Prompt content is reconstructed from the benchmark case; "
            "the harness persists tool results in tool_call spans, not in the prompt."
        ),
    }
    generation_body: dict[str, Any] = {
        "id": generation_id,
        "traceId": trace_id,
        "name": "answer-generation",
        "type": "GENERATION",
        "startTime": iso(start),
        "endTime": iso(end),
        "model": requested_model or None,
        "input": gen_input,
        "output": record.get("answer"),
        "usage": {
            "input": prompt_tokens,
            "output": completion_tokens,
            "total": prompt_tokens + completion_tokens,
            "unit": "TOKENS",
        },
        "metadata": {
            "agent_rounds": n_rounds,
            "agent_seconds": seconds,
            "response_models": record.get("response_models", []),
        },
    }
    events.append(
        {
            "id": deterministic_id(run_name, case_id, arm, round_no, "evt-generation"),
            "type": "observation-create",
            "timestamp": iso(start),
            "body": generation_body,
        }
    )

    # 3. Spans: one per tool call, parented to the generation.
    tool_seconds = [float(tc.get("seconds", 0) or 0) for tc in tool_calls]
    total_tool_seconds = sum(tool_seconds) or 1.0
    cursor = start
    for i, tc in enumerate(tool_calls):
        tc_start = cursor
        share = (tool_seconds[i] / total_tool_seconds) * seconds if seconds > 0 else 0
        tc_end = tc_start + timedelta(seconds=share)
        cursor = tc_end
        name = str(tc.get("name", "tool"))
        events.append(
            {
                "id": deterministic_id(run_name, case_id, arm, round_no, "evt-tool", i),
                "type": "observation-create",
                "timestamp": iso(tc_start),
                "body": {
                    "id": deterministic_id(run_name, case_id, arm, round_no, "tool", i),
                    "traceId": trace_id,
                    "parentObservationId": generation_id,
                    "name": name,
                    "type": "SPAN",
                    "startTime": iso(tc_start),
                    "endTime": iso(tc_end),
                    "input": tc.get("input"),
                    "output": tc.get("output"),
                    "metadata": {
                        "tool_round": tc.get("round"),
                        "tool_seconds": tc.get("seconds"),
                        "arm": arm,
                        "timing_provenance": (
                            "start/end are apportioned from the harness's single "
                            "seconds field; only tool_seconds is directly measured"
                        ),
                    },
                },
            }
        )

    # 4. Score: judge verdict. BOOLEAN so dashboards can aggregate by
    # arm/round/model tag without extra transformation.
    correct = judgment.get("correct")
    events.append(
        {
            "id": deterministic_id(run_name, case_id, arm, round_no, "evt-score"),
            "type": "score-create",
            "timestamp": iso(end),
            "body": {
                "id": deterministic_id(run_name, case_id, arm, round_no, "score"),
                "traceId": trace_id,
                "name": "correct",
                "value": 1 if correct is True else (0 if correct is False else None),
                "dataType": "BOOLEAN",
                "comment": judgment.get("reason") if include_judge_detail else None,
            },
        }
    )
    return events


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    parser.add_argument("--runs", help="Comma-separated run names. Default: all runs with answers.")
    parser.add_argument("--out", type=Path, help="Output NDJSON path. If omitted, print to stdout.")
    parser.add_argument("--check", action="store_true", help="Only report counts, write nothing.")
    parser.add_argument("--include-judge-detail", action="store_true", help="Include judge reason in score comment and trace metadata.")
    args = parser.parse_args()

    run_names = [r.strip() for r in args.runs.split(",")] if args.runs else None

    total_answers = 0
    total_events = 0
    skipped = 0
    by_arm: dict[str, int] = {}
    by_run: dict[str, int] = {}

    out_handle = None
    if args.out and not args.check:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        out_handle = args.out.open("w", encoding="utf-8")

    try:
        for run_name, run_dir, path in iter_answer_files(args.runs_dir, run_names):
            answer = load_answer(path)
            if answer is None:
                skipped += 1
                continue
            events = build_events(
                run_name, run_dir, path, answer, total_answers, args.include_judge_detail
            )
            by_arm[str(answer.get("arm"))] = by_arm.get(str(answer.get("arm")), 0) + 1
            by_run[run_name] = by_run.get(run_name, 0) + 1
            total_answers += 1
            total_events += len(events)
            if out_handle:
                for event in events:
                    out_handle.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
    finally:
        if out_handle:
            out_handle.close()

    print(f"answers mapped: {total_answers}", file=sys.stderr)
    print(f"events emitted: {total_events}", file=sys.stderr)
    print(f"skipped: {skipped}", file=sys.stderr)
    print(f"by run: {json.dumps(by_run, sort_keys=True)}", file=sys.stderr)
    print(f"by arm: {json.dumps(by_arm, sort_keys=True)}", file=sys.stderr)
    if args.out and not args.check:
        print(f"written: {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
