#!/usr/bin/env python3
"""Validate EVIDENCE_LOG.md structure and path:line-range references.

Research artifacts under research/ are read from the workspace. Source paths can
be read from a Git repository at the entry's @commit, which also supports a
research workspace split from the repository under study.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ENTRY_RE = re.compile(r"^### (E-\d+)\b(.*)$", re.MULTILINE)
REF_RE = re.compile(
    r"(?<![\w./-])([A-Za-z0-9_./-]+)"
    r"(?:@([0-9a-fA-F]{7,40}))?:L(\d+)(?:-L?(\d+))?"
    r"(?:@([0-9a-fA-F]{7,40}))?"
)
REQUIRED_FIELDS = (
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
RESEARCH_PREFIXES = ("research/", "oss-recon-kit/")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
    )


def meta_values(meta: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not meta.is_file():
        return values
    for line in read_text(meta).splitlines():
        match = re.match(
            r"\s*(?:[-*]\s*)?(source_repo|source_commit|commit)\s*:\s*`?([^\s`]+)`?",
            line,
            re.IGNORECASE,
        )
        if not match:
            continue
        key = match.group(1).lower()
        values.setdefault(key, match.group(2))
    return values


class SourceReader:
    def __init__(self, workspace: Path, repo: Path | None, default_commit: str | None):
        self.workspace = workspace
        self.repo = repo
        self.default_commit = default_commit
        self.line_cache: dict[tuple[str, str, str], int | None] = {}
        self.tree_cache: dict[str, list[str]] = {}

    def local_lines(self, path: str) -> int | None:
        candidate = self.workspace / path
        if not candidate.is_file():
            return None
        return len(candidate.read_bytes().splitlines())

    def resolve_git_path(self, commit: str, path: str) -> str | None:
        if commit not in self.tree_cache:
            result = git(self.repo, "ls-tree", "-r", "--name-only", commit)
            if result.returncode != 0:
                return None
            self.tree_cache[commit] = result.stdout.decode("utf-8", "replace").splitlines()
        tree = self.tree_cache[commit]
        # Root-level and other exact paths win over unique-basename shorthand.
        if path in tree:
            return path
        if "/" in path:
            return path
        matches = [candidate for candidate in tree if candidate.endswith("/" + path)]
        return matches[0] if len(matches) == 1 else None

    def git_lines(self, commit: str, path: str) -> tuple[int | None, str | None]:
        assert self.repo is not None
        resolved = self.resolve_git_path(commit, path)
        if resolved is None:
            return None, f"ambiguous or missing path {path}@{commit[:7]}"
        key = (commit, resolved, "git")
        if key in self.line_cache:
            return self.line_cache[key], None
        result = git(self.repo, "show", f"{commit}:{resolved}")
        if result.returncode != 0:
            self.line_cache[key] = None
            return None, f"cannot read {resolved}@{commit[:7]}"
        count = len(result.stdout.splitlines())
        self.line_cache[key] = count
        return count, None

    def lines(self, path: str, commit: str | None) -> tuple[int | None, str | None]:
        # Research outputs live in the workspace even when source evidence is
        # read from a separate checkout at a historical commit.
        if path.startswith(RESEARCH_PREFIXES) or commit is None:
            local = self.local_lines(path)
            if local is not None:
                return local, None
        if commit and self.repo:
            return self.git_lines(commit, path)
        local = self.local_lines(path)
        if local is not None:
            return local, None
        if self.repo and self.default_commit:
            return self.git_lines(self.default_commit, path)
        return None, "file not found locally and no readable source@commit"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--log",
        default="research/evidence/EVIDENCE_LOG.md",
        help="evidence log path (default: research/evidence/EVIDENCE_LOG.md)",
    )
    parser.add_argument("--repo", help="Git repository containing the studied source")
    parser.add_argument(
        "--meta",
        default="research/00_meta.md",
        help="research metadata used for source_repo and commit defaults",
    )
    parser.add_argument(
        "--require-commit",
        action="store_true",
        help="fail when an entry heading has no @commit7 anchor",
    )
    args = parser.parse_args()

    log = Path(args.log).resolve()
    workspace = log.parent.parent.parent if log.parent.name == "evidence" else Path.cwd()
    meta_path = Path(args.meta)
    if not meta_path.is_absolute():
        cwd_meta = Path.cwd() / meta_path
        meta_path = cwd_meta if cwd_meta.exists() else workspace / meta_path
    meta = meta_values(meta_path)

    repo_value = args.repo or meta.get("source_repo")
    if repo_value:
        repo = Path(repo_value).expanduser()
        if not repo.is_absolute():
            workspace_candidate = (workspace / repo).resolve()
            cwd_candidate = repo.resolve()
            repo = workspace_candidate if workspace_candidate.exists() else cwd_candidate
        else:
            repo = repo.resolve()
    else:
        repo = None
    if repo is None:
        detected = subprocess.run(
            ["git", "-C", str(Path.cwd()), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
        )
        if detected.returncode == 0:
            repo = Path(detected.stdout.strip())
    if repo is not None and not (repo / ".git").exists():
        print(f"warning: --repo is not a Git worktree: {repo}")
        repo = None

    if not log.is_file():
        print(f"ERROR: evidence log not found: {log}")
        return 1

    text = read_text(log)
    matches = list(ENTRY_RE.finditer(text))
    problems = 0
    commit_warnings = 0
    checked_refs = 0
    reader = SourceReader(
        workspace, repo, meta.get("commit") or meta.get("source_commit")
    )

    for index, match in enumerate(matches):
        entry_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[match.start() : entry_end]
        entry_id = match.group(1)
        heading = match.group(2)
        heading_commit = re.search(r"@([0-9a-fA-F]{7,40})", heading)
        entry_commit = heading_commit.group(1) if heading_commit else None

        for field in REQUIRED_FIELDS:
            if field not in block:
                print(f"{entry_id} missing {field}")
                problems += 1

        run_field = re.search(r"^- Run:\s*(.*)$", block, re.MULTILINE)
        run_commit = None
        if run_field:
            run_anchor = re.search(r"\bcommit:\s*([0-9a-fA-F]{7,40})\b", run_field.group(1))
            run_commit = run_anchor.group(1) if run_anchor else None
        if args.require_commit and not entry_commit and not run_commit:
            print(
                f"{entry_id} missing @commit7 in heading or 'commit: <sha>' on Run field "
                "(--require-commit)"
            )
            problems += 1
        if not entry_commit and "@" not in block and not run_commit:
            commit_warnings += 1

        for ref in REF_RE.finditer(block):
            path, start, end = (
                ref.group(1),
                int(ref.group(3)),
                int(ref.group(4) or ref.group(3)),
            )
            ref_commit = ref.group(2) or ref.group(5)
            if path.startswith(("http://", "https://")):
                continue
            checked_refs += 1
            commit = ref_commit or entry_commit
            count, error = reader.lines(path, commit)
            if error:
                print(f"{entry_id} {error}: {path}")
                problems += 1
                continue
            if count is None:
                print(f"{entry_id} unable to verify {path}")
                problems += 1
                continue
            if start < 1 or end < start or start > count or end > count:
                print(
                    f"{entry_id} bad range {path}:L{start}-L{end} "
                    f"(file lines {count})"
                )
                problems += 1

    print(
        f"entries: {len(matches)}; references: {checked_refs}; "
        f"problems: {problems}; commit warnings: {commit_warnings}"
    )
    if commit_warnings and not args.require_commit:
        print("hint: add @commit7 to entry headings, then enforce with --require-commit")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
