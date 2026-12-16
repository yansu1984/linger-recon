#!/usr/bin/env python3
"""File-backed Orca loop: task claims, leases, wake events, and safe merges.

The script coordinates state; it never calls a model or edits findings. Workers
write only their own draft. The coordinator is the single writer of the shared
evidence log and merges completed drafts with atomic E-ID allocation.

State layout (default research/orca/):
  run.json             goal, budget, next task number
  tasks/t001.json      immutable question plus rework feedback
  claims/t001/         exists only while claimed; claim.json holds the token
  drafts/t001-a1.md    worker-owned, attempt-specific evidence draft
  results/t001.json    terminal result and optional merge metadata
  merged/t001.json     idempotent merge receipt
  events.jsonl         append-only completion/wake log

Python 3.9+. No third-party dependencies.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import re
import shutil
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

TASK_ID_RE = re.compile(r"^t\d{3,}$")
E_HEADING_RE = re.compile(r"^### (E-\d+|E-XXX|E-DRAFT)\b.*$", re.MULTILINE)
E_ID_RE = re.compile(r"^### E-(\d+)\b", re.MULTILINE)
REQUIRED_DRAFT_FIELDS = (
    "Claim:",
    "Source-type:",
    "Evidence:",
    "Test:",
    "Run:",
    "Counter-evidence:",
    "Confidence:",
    "Status:",
    "Implication:",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def atomic_write(path: Path, value: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    mode = "wb" if isinstance(value, bytes) else "w"
    kwargs = {} if isinstance(value, bytes) else {"encoding": "utf-8"}
    with open(tmp, mode, **kwargs) as handle:
        handle.write(value)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def write_json(path: Path, value: Any) -> None:
    atomic_write(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


@contextlib.contextmanager
def lock_file(path: Path) -> Iterator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


class Orca:
    def __init__(self, state: Path, log: Path):
        self.state = state.resolve()
        self.log = log.resolve()
        self.run_path = self.state / "run.json"
        self.tasks = self.state / "tasks"
        self.claims = self.state / "claims"
        self.drafts = self.state / "drafts"
        self.results = self.state / "results"
        self.merged = self.state / "merged"
        self.archive = self.state / "archive"
        self.events = self.state / "events.jsonl"
        self.fifo = self.state / "events.fifo"

    def require_run(self) -> dict[str, Any]:
        if not self.run_path.is_file():
            raise SystemExit("no Orca run; run: python3 scripts/orca.py init --goal ...")
        return read_json(self.run_path)

    def save_run(self, run: dict[str, Any]) -> None:
        write_json(self.run_path, run)

    def ensure_layout(self) -> None:
        for directory in (
            self.tasks,
            self.claims,
            self.drafts,
            self.results,
            self.merged,
            self.archive,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        self.events.touch(exist_ok=True)
        ignore = self.state / ".gitignore"
        if not ignore.exists():
            atomic_write(ignore, "# Local task prompts and raw drafts may contain absolute paths.\n*\n")
        if hasattr(os, "mkfifo") and not self.fifo.exists():
            try:
                os.mkfifo(self.fifo, 0o600)
            except FileExistsError:
                pass

    def emit(self, kind: str, task_id: str | None = None, **fields: Any) -> int:
        event = {
            "seq": 0,
            "at": now_iso(),
            "type": kind,
            "task": task_id,
            **fields,
        }
        with lock_file(self.state / ".events.lock"):
            lines = self.events.read_text(encoding="utf-8").splitlines()
            event["seq"] = len(lines) + 1
            with self.events.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        self.wake()
        return event["seq"]

    def wake(self) -> None:
        if not self.fifo.exists():
            return
        try:
            fd = os.open(self.fifo, os.O_WRONLY | os.O_NONBLOCK)
        except OSError:
            return
        try:
            os.write(fd, b"x")
        except OSError:
            pass
        finally:
            os.close(fd)

    def read_events(self, after: int) -> list[dict[str, Any]]:
        if not self.events.is_file():
            return []
        result = []
        for line in self.events.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if int(event.get("seq", 0)) > after:
                result.append(event)
        return result

    def task_path(self, task_id: str) -> Path:
        if not TASK_ID_RE.match(task_id):
            raise SystemExit(f"invalid task id: {task_id}")
        return self.tasks / f"{task_id}.json"

    def result_path(self, task_id: str) -> Path:
        return self.results / f"{task_id}.json"

    def claim_path(self, task_id: str) -> Path:
        return self.claims / task_id

    def load_task(self, task_id: str) -> dict[str, Any]:
        path = self.task_path(task_id)
        if not path.is_file():
            raise SystemExit(f"unknown task: {task_id}")
        return read_json(path)

    def all_tasks(self) -> list[dict[str, Any]]:
        tasks = []
        for path in sorted(self.tasks.glob("t*.json")):
            try:
                tasks.append(read_json(path))
            except (OSError, json.JSONDecodeError):
                continue
        return sorted(tasks, key=lambda item: (-int(item.get("priority", 0)), item["id"]))

    def result(self, task_id: str) -> dict[str, Any] | None:
        path = self.result_path(task_id)
        return read_json(path) if path.is_file() else None

    def claim(self, task_id: str) -> dict[str, Any] | None:
        path = self.claim_path(task_id) / "claim.json"
        return read_json(path) if path.is_file() else None

    def is_claimed(self, task_id: str) -> bool:
        return self.claim_path(task_id).is_dir()

    def dependencies_met(self, task: dict[str, Any]) -> bool:
        for dep in task.get("depends_on", []):
            result = self.result(dep)
            if not result or result.get("status") != "done":
                return False
        return True

    def budget_left(self, run: dict[str, Any]) -> tuple[bool, str]:
        if run.get("status") != "active":
            return False, f"run {run.get('status')}"
        elapsed = time.time() - run["started_epoch"]
        if elapsed > int(run.get("max_minutes", 180)) * 60:
            return False, "time budget exhausted"
        return True, "ok"

    def counts(self) -> dict[str, int]:
        counts = {
            "pending": 0,
            "claimed": 0,
            "done_unmerged": 0,
            "merged": 0,
            "failed": 0,
            "blocked": 0,
            "rejected": 0,
        }
        for task in self.all_tasks():
            task_id = task["id"]
            result = self.result(task_id)
            if result:
                status = result.get("status")
                if status == "done":
                    if result.get("merged_at"):
                        counts["merged"] += 1
                    else:
                        counts["done_unmerged"] += 1
                elif status in ("failed", "blocked", "rejected"):
                    counts[status] += 1
            elif self.is_claimed(task_id):
                counts["claimed"] += 1
            else:
                counts["pending"] += 1
        return counts

    def active_claims(self) -> list[dict[str, Any]]:
        claims = []
        for directory in sorted(self.claims.glob("t*")):
            path = directory / "claim.json"
            if path.is_file():
                claims.append(read_json(path))
        return claims

    def next_cursor(self) -> int:
        return len(self.events.read_text(encoding="utf-8").splitlines()) if self.events.exists() else 0

    def wait_for_events(self, after: int, timeout: float) -> list[dict[str, Any]]:
        events = self.read_events(after)
        if events:
            return events
        deadline = time.monotonic() + max(0.0, timeout)
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            wait_s = min(remaining, 300.0)
            if self.fifo.exists() and hasattr(os, "O_NONBLOCK"):
                try:
                    # Keeping a write end open prevents immediate EOF wakeups.
                    fd = os.open(self.fifo, os.O_RDWR | os.O_NONBLOCK)
                    try:
                        events = self.read_events(after)
                        if events:
                            return events
                        import select

                        readable, _, _ = select.select([fd], [], [], wait_s)
                        if readable:
                            with contextlib.suppress(BlockingIOError):
                                while os.read(fd, 65536):
                                    pass
                    finally:
                        os.close(fd)
                except OSError:
                    time.sleep(min(wait_s, 2.0))
            else:
                # Portable fallback; the FIFO path above is event-driven.
                time.sleep(min(wait_s, 2.0))
            events = self.read_events(after)
            if events:
                return events
        return []


def task_spec_from_args(args: argparse.Namespace) -> dict[str, Any]:
    if args.file:
        value = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if isinstance(value, dict):
            return value
        raise SystemExit("--file must contain one task object; use add-batch for a list")
    if not args.title or not args.question:
        raise SystemExit("add requires --title and --question (or --file task.json)")
    return {
        "title": args.title,
        "question": args.question,
        "role": args.role,
        "scope": args.scope or [],
        "depends_on": args.depends_on or [],
        "priority": args.priority,
        "max_minutes": args.max_minutes,
    }


def normalize_spec(spec: dict[str, Any]) -> dict[str, Any]:
    title = str(spec.get("title", "")).strip()
    question = str(spec.get("question", "")).strip()
    if not title or not question:
        raise SystemExit("each task needs non-empty title and question")
    depends = spec.get("depends_on", [])
    if isinstance(depends, str):
        depends = [item.strip() for item in depends.split(",") if item.strip()]
    scope = spec.get("scope", [])
    if isinstance(scope, str):
        scope = [item.strip() for item in scope.split(",") if item.strip()]
    return {
        "title": title,
        "question": question,
        "role": spec.get("role", "tracer"),
        "scope": scope,
        "depends_on": depends,
        "priority": int(spec.get("priority", 0)),
        "max_minutes": int(spec.get("max_minutes", 20)),
        "created_at": now_iso(),
        "feedback": [],
    }


def cmd_init(orca: Orca, args: argparse.Namespace) -> int:
    orca.ensure_layout()
    if orca.run_path.exists():
        run = orca.require_run()
        print(f"run exists: {run['id']} status={run['status']} goal={run['goal']}")
        return 0
    run = {
        "id": f"orca-{time.strftime('%Y%m%d-%H%M%S')}",
        "goal": args.goal,
        "status": "active",
        "started_at": now_iso(),
        "started_epoch": time.time(),
        "max_tasks": args.max_tasks,
        "max_minutes": args.max_minutes,
        "next_task": 1,
    }
    orca.save_run(run)
    orca.emit("run.started", goal=args.goal)
    print(json.dumps(run, ensure_ascii=False))
    return 0


def add_tasks(orca: Orca, specs: list[dict[str, Any]]) -> list[str]:
    with lock_file(orca.state / ".queue.lock"):
        added = add_tasks_locked(orca, specs)
    for task_id in added:
        orca.emit("task.added", task_id)
    return added


def add_tasks_locked(orca: Orca, specs: list[dict[str, Any]]) -> list[str]:
    added = []
    run = orca.require_run()
    normalized = [normalize_spec(raw) for raw in specs]
    first_number = int(run["next_task"])
    if first_number + len(normalized) - 1 > int(run.get("max_tasks", 60)):
        raise SystemExit(
            f"task budget reached ({run['max_tasks']}); batch would exceed it; no tasks added"
        )
    for task in normalized:
        number = int(run["next_task"])
        task_id = f"t{number:03d}"
        task["id"] = task_id
        task["attempts"] = 0
        write_json(orca.task_path(task_id), task)
        run["next_task"] = number + 1
        added.append(task_id)
    orca.save_run(run)
    return added


def run_allows_followups(orca: Orca) -> bool:
    run = orca.require_run()
    okay, _ = orca.budget_left(run)
    return okay and int(run["next_task"]) <= int(run.get("max_tasks", 60))


def cmd_add(orca: Orca, args: argparse.Namespace) -> int:
    ids = add_tasks(orca, [task_spec_from_args(args)])
    print(ids[0])
    return 0


def cmd_add_batch(orca: Orca, args: argparse.Namespace) -> int:
    value = json.loads(Path(args.file).read_text(encoding="utf-8"))
    specs = value.get("tasks", []) if isinstance(value, dict) else value
    if not isinstance(specs, list):
        raise SystemExit("batch file must be a list or {'tasks': [...]}")
    ids = add_tasks(orca, specs)
    print("\n".join(ids))
    return 0


def claim_one(orca: Orca, worker: str, requested_task: str | None = None) -> tuple[dict[str, Any] | None, str]:
    with lock_file(orca.state / ".queue.lock"):
        run = orca.require_run()
        okay, reason = orca.budget_left(run)
        if not okay:
            return None, reason
        for task in orca.all_tasks():
            task_id = task["id"]
            if requested_task and task_id != requested_task:
                continue
            if orca.result(task_id) or orca.is_claimed(task_id):
                continue
            if not orca.dependencies_met(task):
                continue
            task["attempts"] = int(task.get("attempts", 0)) + 1
            attempt = task["attempts"]
            write_json(orca.task_path(task_id), task)
            token = uuid.uuid4().hex
            claimed_at = time.time()
            claim = {
                "task": task_id,
                "worker": worker,
                "token": token,
                "attempt": attempt,
                "claimed_at": now_iso(),
                "claimed_epoch": claimed_at,
                "lease_until": claimed_at + int(task.get("max_minutes", 20)) * 60,
                "lease_seconds": int(task.get("max_minutes", 20)) * 60,
                "draft_path": str(orca.drafts / f"{task_id}-a{attempt}.md"),
            }
            directory = orca.claim_path(task_id)
            directory.mkdir(parents=True, exist_ok=False)
            write_json(directory / "claim.json", claim)
            orca.emit("task.claimed", task_id, worker=worker, attempt=attempt)
            output = dict(task)
            output["claim"] = claim
            output["draft_path"] = claim["draft_path"]
            return output, "claimed"
    return None, "no eligible task"


def cmd_claim(orca: Orca, args: argparse.Namespace) -> int:
    task, reason = claim_one(orca, args.worker, args.task)
    if task is None and args.wait:
        after = orca.next_cursor()
        deadline = time.monotonic() + args.timeout
        while task is None and time.monotonic() < deadline:
            orca.wait_for_events(after, min(deadline - time.monotonic(), 60.0))
            after = orca.next_cursor()
            task, reason = claim_one(orca, args.worker, args.task)
    if task is None:
        print(json.dumps({"claimed": False, "reason": reason, "counts": orca.counts()}))
        return 3 if reason == "no eligible task" else 4
    print(json.dumps(task, ensure_ascii=False, indent=2))
    return 0


def verified_claim(orca: Orca, task_id: str, token: str) -> dict[str, Any]:
    claim = orca.claim(task_id)
    if not claim:
        raise SystemExit(f"task {task_id} is not actively claimed; do not write a late result")
    try:
        valid_token = uuid.UUID(token).hex == token
    except (ValueError, AttributeError):
        valid_token = False
    if not token or not valid_token:
        raise SystemExit("invalid claim token")
    if claim["token"] != token:
        raise SystemExit("claim token mismatch; the lease may have been reclaimed")
    return claim


def cmd_heartbeat(orca: Orca, args: argparse.Namespace) -> int:
    with lock_file(orca.state / ".queue.lock"):
        claim = verified_claim(orca, args.task, args.token)
        claim["lease_until"] = time.time() + int(claim["lease_seconds"])
        claim["heartbeat_at"] = now_iso()
        write_json(orca.claim_path(args.task) / "claim.json", claim)
    print("ok")
    return 0


def cmd_complete(orca: Orca, args: argparse.Namespace) -> int:
    created_followups: list[str] = []
    with lock_file(orca.state / ".queue.lock"):
        claim = verified_claim(orca, args.task, args.token)
        if orca.result(args.task):
            raise SystemExit("result already exists")
        status = args.status
        draft_path = Path(claim["draft_path"])
        if status == "done":
            if not draft_path.is_file():
                raise SystemExit(f"draft not found: {draft_path}")
            draft = draft_path.read_text(encoding="utf-8")
            headings = E_HEADING_RE.findall(draft)
            if len(headings) != 1:
                raise SystemExit("done draft must contain exactly one '### E-DRAFT ...' block")
            missing = [field for field in REQUIRED_DRAFT_FIELDS if field not in draft]
            if missing:
                raise SystemExit("draft missing fields: " + ", ".join(missing))
        elif not args.reason:
            raise SystemExit(f"{status} requires --reason")
        followups = []
        if args.followups:
            value = json.loads(Path(args.followups).read_text(encoding="utf-8"))
            followups = value.get("tasks", []) if isinstance(value, dict) else value
            if not isinstance(followups, list):
                raise SystemExit("followups must be a list of task objects")
        result = {
            "task": args.task,
            "worker": claim["worker"],
            "attempt": claim["attempt"],
            "status": status,
            "summary": args.summary or args.reason or "",
            "reason": args.reason or "",
            "draft_path": str(draft_path) if status == "done" else None,
            "followups": followups,
            "completed_at": now_iso(),
        }
        write_json(orca.result_path(args.task), result)
        if followups and run_allows_followups(orca):
            created_followups = add_tasks_locked(orca, followups)
            result["created_followups"] = created_followups
            write_json(orca.result_path(args.task), result)
        archive = orca.archive / f"{args.task}-a{claim['attempt']}-{uuid.uuid4().hex[:6]}"
        os.replace(orca.claim_path(args.task), archive)
    orca.emit(f"task.{status}", args.task, worker=claim["worker"], summary=result["summary"])
    print(json.dumps(result, ensure_ascii=False))
    return 0


def next_evidence_id(log_text: str) -> int:
    ids = [int(value) for value in E_ID_RE.findall(log_text)]
    return max(ids, default=0) + 1


def merged_id_for_marker(log_text: str, task_id: str) -> str | None:
    pattern = re.compile(
        r"^### (E-\d+)\b[^\n]*\n<!-- orca:task="
        + re.escape(task_id)
        + r"\s+attempt=\d+\s+sha256=[0-9a-f]+ -->",
        re.MULTILINE,
    )
    match = pattern.search(log_text)
    return match.group(1) if match else None


def validate_draft(orca: Orca, task_id: str, draft: str, require_commit: bool) -> None:
    validator = Path(__file__).with_name("verify_evidence.py")
    if not validator.is_file():
        return
    staged = orca.state / f".validate-{task_id}.md"
    candidate = re.sub(
        r"^### (?:E-\d+|E-XXX|E-DRAFT)\b",
        "### E-999",
        draft,
        count=1,
        flags=re.MULTILINE,
    )
    atomic_write(staged, candidate)
    workspace = (
        orca.log.parents[2]
        if orca.log.parent.name == "evidence" and orca.log.parent.parent.name == "research"
        else Path.cwd()
    )
    command = [sys.executable, str(validator), "--log", str(staged)]
    if require_commit:
        command.append("--require-commit")
    try:
        completed = __import__("subprocess").run(
            command,
            cwd=str(workspace),
            capture_output=True,
            text=True,
            timeout=60,
        )
    finally:
        with contextlib.suppress(OSError):
            staged.unlink()
    if completed.returncode != 0:
        detail = (completed.stdout + completed.stderr).strip()
        raise SystemExit(f"{task_id}: draft validation failed; reopen with feedback:\n{detail}")


def merge_one(orca: Orca, task_id: str, require_commit: bool = True) -> str | None:
    result = orca.result(task_id)
    if not result or result.get("status") != "done":
        return None
    if result.get("merged_at"):
        return result.get("evidence_id")
    draft_path = Path(result["draft_path"])
    if not draft_path.is_file():
        raise SystemExit(f"{task_id}: missing draft {draft_path}")
    draft = draft_path.read_text(encoding="utf-8").strip() + "\n"
    digest = __import__("hashlib").sha256(draft.encode("utf-8")).hexdigest()
    with lock_file(orca.state / ".queue.lock"):
        with lock_file(orca.state / ".merge.lock"):
            # Re-read under both locks: reopen and merge cannot race.
            result = orca.result(task_id) or result
            if result.get("merged_at"):
                return result.get("evidence_id")
            log_text = orca.log.read_text(encoding="utf-8") if orca.log.exists() else "# Evidence Log\n"
            existing = merged_id_for_marker(log_text, task_id)
            if existing:
                evidence_id = existing
            else:
                validate_draft(orca, task_id, draft, require_commit)
                number = next_evidence_id(log_text)
                evidence_id = f"E-{number:03d}"
                draft, replacements = re.subn(
                    r"^### (?:E-\d+|E-XXX|E-DRAFT)\b",
                    f"### {evidence_id}",
                    draft,
                    count=1,
                    flags=re.MULTILINE,
                )
                if replacements != 1:
                    raise SystemExit(f"{task_id}: cannot normalize evidence heading")
                marker = (
                    f"<!-- orca:task={task_id} attempt={result['attempt']} sha256={digest} -->\n"
                )
                heading_end = draft.index("\n") + 1
                block = draft[:heading_end] + marker + draft[heading_end:]
                prefix = "" if log_text.endswith("\n") or not log_text else "\n"
                if not log_text.endswith("\n\n"):
                    prefix += "\n" if log_text.endswith("\n") else "\n\n"
                atomic_write(orca.log, log_text + prefix + block)
            receipt = {
                "task": task_id,
                "evidence_id": evidence_id,
                "merged_at": now_iso(),
                "draft_sha256": digest,
                "worker": result.get("worker"),
            }
            write_json(orca.merged / f"{task_id}.json", receipt)
            result["evidence_id"] = evidence_id
            result["merged_at"] = receipt["merged_at"]
            result["draft_sha256"] = digest
            write_json(orca.result_path(task_id), result)
    orca.emit("task.merged", task_id, evidence_id=evidence_id)
    return evidence_id


def cmd_merge(orca: Orca, args: argparse.Namespace) -> int:
    if args.task:
        ids = [args.task]
    else:
        ids = [
            task["id"]
            for task in orca.all_tasks()
            if (result := orca.result(task["id"]))
            and result.get("status") == "done"
            and not result.get("merged_at")
        ]
    merged = []
    for task_id in ids:
        evidence_id = merge_one(orca, task_id, args.require_commit)
        if evidence_id:
            merged.append({"task": task_id, "evidence": evidence_id})
    print(json.dumps({"merged": merged}, ensure_ascii=False))
    return 0


def cmd_reopen(orca: Orca, args: argparse.Namespace) -> int:
    with lock_file(orca.state / ".queue.lock"):
        result = orca.result(args.task)
        if not result:
            raise SystemExit("only a completed task can be reopened")
        if result.get("merged_at"):
            raise SystemExit("merged evidence is append-only; create a correction/follow-up task")
        task = orca.load_task(args.task)
        task.setdefault("feedback", []).append({"at": now_iso(), "reason": args.reason})
        write_json(orca.task_path(args.task), task)
        archive = orca.archive / f"{args.task}-result-{uuid.uuid4().hex[:8]}.json"
        os.replace(orca.result_path(args.task), archive)
    orca.emit("task.reopened", args.task, reason=args.reason)
    print(f"reopened {args.task}; feedback added for next attempt")
    return 0


def cmd_reap(orca: Orca, args: argparse.Namespace) -> int:
    reaped = []
    with lock_file(orca.state / ".queue.lock"):
        for claim in orca.active_claims():
            task_id = claim["task"]
            if not args.force and claim["lease_until"] > time.time():
                continue
            task = orca.load_task(task_id)
            archive = orca.archive / f"{task_id}-a{claim['attempt']}-expired"
            if archive.exists():
                archive = orca.archive / f"{task_id}-a{claim['attempt']}-{uuid.uuid4().hex[:6]}"
            os.replace(orca.claim_path(task_id), archive)
            if int(task.get("attempts", 0)) >= args.max_attempts:
                result = {
                    "task": task_id,
                    "worker": claim["worker"],
                    "attempt": claim["attempt"],
                    "status": "failed",
                    "reason": "lease expired and max attempts reached",
                    "summary": "NOT_RUN: worker lease expired",
                    "completed_at": now_iso(),
                }
                write_json(orca.result_path(task_id), result)
                kind = "task.failed"
            else:
                kind = "task.requeued"
            reaped.append(task_id)
            orca.emit(kind, task_id, worker=claim["worker"])
    print(json.dumps({"reaped": reaped}))
    return 0


def cmd_list(orca: Orca, args: argparse.Namespace) -> int:
    rows = []
    for task in orca.all_tasks():
        task_id = task["id"]
        result = orca.result(task_id)
        claim = orca.claim(task_id)
        if result:
            state = result["status"] + (":merged" if result.get("merged_at") else ":unmerged")
        elif claim:
            state = f"claimed:{claim['worker']}:a{claim['attempt']}"
        elif not orca.dependencies_met(task):
            state = "waiting-deps"
        else:
            state = "pending"
        row = {
            "id": task_id,
            "state": state,
            "priority": task.get("priority", 0),
            "attempts": task.get("attempts", 0),
            "title": task["title"],
        }
        if args.json:
            rows.append(row)
        else:
            print(f"{task_id}  {state:24}  p{row['priority']:<3}  {row['title']}")
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


def cmd_status(orca: Orca, args: argparse.Namespace) -> int:
    run = orca.require_run()
    payload = {
        "run": run,
        "counts": orca.counts(),
        "active_claims": [
            {"task": c["task"], "worker": c["worker"], "attempt": c["attempt"]}
            for c in orca.active_claims()
        ],
        "cursor": orca.next_cursor(),
        "budget_ok": orca.budget_left(run),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_wait(orca: Orca, args: argparse.Namespace) -> int:
    events = orca.wait_for_events(args.after, args.timeout)
    payload = {
        "events": events,
        "next_cursor": orca.next_cursor(),
        "timed_out": not events,
        "counts": orca.counts(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_followups(orca: Orca, args: argparse.Namespace) -> int:
    values = []
    for task in orca.all_tasks():
        result = orca.result(task["id"])
        if result and result.get("followups"):
            values.extend(result["followups"])
    print(json.dumps(values, ensure_ascii=False, indent=2))
    return 0


def cmd_stop_resume(orca: Orca, args: argparse.Namespace) -> int:
    run = orca.require_run()
    if args.command == "resume":
        stopped_at = run.get("stopped_epoch")
        if stopped_at:
            run["started_epoch"] = time.time() - max(0.0, stopped_at - run["started_epoch"])
            run.pop("stopped_epoch", None)
        run["status"] = "active"
    else:
        run["status"] = "stopped"
        run["stopped_epoch"] = time.time()
    orca.save_run(run)
    orca.emit(f"run.{run['status']}")
    print(run["status"])
    return 0


def cmd_worker_prompt(orca: Orca, args: argparse.Namespace) -> int:
    task = orca.load_task(args.task)
    claim = orca.claim(args.task)
    if not claim:
        raise SystemExit("task is not claimed; run claim first")
    feedback = task.get("feedback", [])
    prompt = f"""你是 Orca worker，只负责 {task['id']}，不派生 subagent，不修改共享 research 文件，不 commit。

工作区：{orca.log.parents[2] if orca.log.parent.name == 'evidence' else Path.cwd()}
状态目录：{orca.state}
任务：{task['title']}
问题：{task['question']}
建议范围：{', '.join(task.get('scope', [])) or '按证据需要自行缩小'}
角色：{task.get('role')}
claim token：{claim['token']}
草稿路径：{claim['draft_path']}
"""
    if feedback:
        prompt += "\n上一轮验收反馈（必须逐条修正）：\n" + "\n".join(
            f"- {item.get('reason')}" for item in feedback
        )
    prompt += f"""

纪律：
1. 只回答这一个问题；不整仓通读。时间盒 {task.get('max_minutes', 20)} 分钟，超时就收敛为 PARTIAL/NOT_RUN。
2. 不修改 EVIDENCE_LOG、findings、questions、report 或其他任务草稿；只写上述 draft_path 和 /tmp 原始结果。
3. 草稿标题为 `### E-DRAFT <判断> @commit7`，包含 Claim/Source-type/Evidence/Test/Run/Counter-evidence/Confidence/Status/Implication 全部字段。
4. 主动找反例。引用必须来自实际读取，行号对应固定 commit；未运行写 NOT_RUN 和原因。
5. 草稿按公开标准脱敏：不得包含 token/cookie/密码/私人代理/内部 ID。
6. 完成后执行：
   python3 scripts/orca.py --state {orca.state} complete {task['id']} --token {claim['token']} --summary "<结论>"
   无法完成时改用 --status blocked --reason "<具体阻塞>"。有后续问题时加 --followups <json-file>。
7. 不要 merge，不要修改共享 findings。最后只返回 ≤200 字结论和草稿路径。
"""
    print(prompt)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", default="research/orca", help="state directory")
    parser.add_argument("--log", default="research/evidence/EVIDENCE_LOG.md", help="shared evidence log")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init")
    p.add_argument("--goal", required=True)
    p.add_argument("--max-tasks", type=int, default=60)
    p.add_argument("--max-minutes", type=int, default=180)
    p.set_defaults(func=cmd_init)

    for name in ("add",):
        p = sub.add_parser(name)
        p.add_argument("--title")
        p.add_argument("--question")
        p.add_argument("--file", help="JSON object with task fields")
        p.add_argument("--role", default="tracer")
        p.add_argument("--scope", nargs="*", default=[])
        p.add_argument("--depends-on", nargs="*", default=[])
        p.add_argument("--priority", type=int, default=0)
        p.add_argument("--max-minutes", type=int, default=20)
        p.set_defaults(func=cmd_add)

    p = sub.add_parser("add-batch")
    p.add_argument("file")
    p.set_defaults(func=cmd_add_batch)

    p = sub.add_parser("claim")
    p.add_argument("--worker", required=True)
    p.add_argument("--task", help="claim a specific task id")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--timeout", type=float, default=600)
    p.set_defaults(func=cmd_claim)

    p = sub.add_parser("heartbeat")
    p.add_argument("task")
    p.add_argument("--token", required=True)
    p.set_defaults(func=cmd_heartbeat)

    p = sub.add_parser("complete")
    p.add_argument("task")
    p.add_argument("--token", required=True)
    p.add_argument("--status", choices=("done", "failed", "blocked"), default="done")
    p.add_argument("--summary")
    p.add_argument("--reason")
    p.add_argument("--followups", help="JSON file containing follow-up task objects")
    p.set_defaults(func=cmd_complete)

    p = sub.add_parser("merge")
    p.add_argument("task", nargs="?")
    p.add_argument("--require-commit", action="store_true")
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("reopen")
    p.add_argument("task")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_reopen)

    p = sub.add_parser("reap")
    p.add_argument("--force", action="store_true")
    p.add_argument("--max-attempts", type=int, default=2)
    p.set_defaults(func=cmd_reap)

    p = sub.add_parser("list")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("status")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("wait")
    p.add_argument("--after", type=int, required=True)
    p.add_argument("--timeout", type=float, default=300)
    p.set_defaults(func=cmd_wait)

    p = sub.add_parser("followups")
    p.set_defaults(func=cmd_followups)

    p = sub.add_parser("worker-prompt")
    p.add_argument("task")
    p.set_defaults(func=cmd_worker_prompt)

    for name in ("stop", "resume"):
        p = sub.add_parser(name)
        p.set_defaults(func=cmd_stop_resume)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    orca = Orca(Path(args.state), Path(args.log))
    orca.ensure_layout()
    return args.func(orca, args)


if __name__ == "__main__":
    sys.exit(main())
