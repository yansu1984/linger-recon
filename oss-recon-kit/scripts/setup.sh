#!/usr/bin/env bash
# Initialize a recon workspace. Safe to rerun: existing research notes and
# metadata are preserved. Run from the workspace root (the directory containing
# research/, scripts/ and workflows/).
set -euo pipefail

mkdir -p research/evidence research/03_hotspots research/04_traces \
  research/05_graphs research/07_bench

if [ ! -f research/evidence/EVIDENCE_LOG.md ]; then
  cat >research/evidence/EVIDENCE_LOG.md <<'EOF'
# Evidence Log

Append one `### E-XXX` block per judgment, following
`templates/evidence_entry.md`. Validate with
`python3 scripts/verify_evidence.py` before writing the report.
EOF
  echo "created research/evidence/EVIDENCE_LOG.md"
else
  echo "kept existing research/evidence/EVIDENCE_LOG.md"
fi

head_commit=$(git rev-parse HEAD 2>/dev/null || true)
if [ ! -f research/00_meta.md ]; then
  printf '# 00 Meta\n\ncommit: %s\n' "${head_commit:-UNKNOWN (not a Git checkout)}" \
    >research/00_meta.md
  echo "created research/00_meta.md at ${head_commit:-UNKNOWN}"
else
  echo "kept existing research/00_meta.md"
  if [ -n "$head_commit" ]; then
    echo "current source checkout HEAD: $head_commit (not written; append a re-pin note if needed)"
  fi
fi

for tool in git rg python3 node; do
  if command -v "$tool" >/dev/null 2>&1; then
    echo "ok      $tool ($(command -v "$tool"))"
  else
    echo "MISSING $tool"
  fi
done
