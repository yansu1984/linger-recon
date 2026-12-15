#!/usr/bin/env bash
# Generate dependency graphs without modifying the repository under study.
# Run from the recon workspace; outputs default to research/05_graphs/.
set -uo pipefail

usage() {
  cat <<'EOF'
Usage: bash scripts/dep_graph.sh [options] [js/ts roots...]

Options:
  --repo PATH     Repository under study (default: source_repo from
                  research/00_meta.md, or the current directory).
  --out PATH      Output directory (default: research/05_graphs).
  --config PATH   Existing dependency-cruiser config. If omitted, a temporary
                  read-only config is used; no config is written to the repo.
  -h, --help      Show this help.

Missing optional tools and failed graph commands are reported explicitly and
make the final exit status non-zero. Set RECON_SKIP_PYTHON=1 to skip Python.
EOF
}

REPO=""
OUT="research/05_graphs"
CONFIG=""
ROOTS=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --repo) REPO="${2:-}"; shift 2 ;;
    --out) OUT="${2:-}"; shift 2 ;;
    --config) CONFIG="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    --) shift; ROOTS+=("$@"); break ;;
    -*) echo "ERROR: unknown option $1" >&2; usage >&2; exit 2 ;;
    *) ROOTS+=("$1"); shift ;;
  esac
done

if [ -z "$REPO" ] && [ -f research/00_meta.md ]; then
  REPO=$(sed -n 's/^[[:space:]]*[-*]\{0,1\}[[:space:]]*source_repo:[[:space:]]*//p' research/00_meta.md | head -1)
  REPO=${REPO//\`/}
fi
REPO=${REPO:-.}
if [ ! -d "$REPO" ]; then
  echo "ERROR: --repo does not exist: $REPO" >&2
  exit 2
fi
REPO=$(cd "$REPO" && pwd)
mkdir -p "$OUT" || exit 2
OUT=$(cd "$OUT" && pwd)

failures=0
warnings=0
produced=0

# run_capture NAME TARGET COMMAND...
# stdout is the graph artifact; stderr is retained only when useful.
run_capture() {
  local name=$1 target=$2
  shift 2
  local tmp="$OUT/.${name}.tmp" log="$OUT/${name}.error.log"
  echo "RUN  $name"
  if (cd "$REPO" && "$@") >"$tmp" 2>"$log"; then
    if [ -s "$tmp" ]; then
      mv "$tmp" "$target"
      rm -f "$log"
      produced=$((produced + 1))
      echo "OK   $name -> $target"
    else
      rm -f "$tmp"
      failures=$((failures + 1))
      echo "FAIL $name: command succeeded but produced an empty graph" >&2
    fi
  else
    local rc=$?
    if [ -s "$tmp" ]; then
      mv "$tmp" "$target"
      produced=$((produced + 1))
      failures=$((failures + 1))
      echo "FAIL $name exited $rc; graph kept at $target (log: $log)" >&2
      tail -20 "$log" >&2
    else
      rm -f "$tmp"
      failures=$((failures + 1))
      echo "FAIL $name exited $rc (log: $log)" >&2
      tail -30 "$log" >&2
    fi
  fi
}

run_pydeps() {
  local dir=$1 base log rc
  base=$(basename "$dir")
  log="$OUT/py_${base}.error.log"
  echo "RUN  pydeps $dir"
  if (cd "$REPO" && PYTHONDONTWRITEBYTECODE=1 "${PYDEPS[@]}" \
      --noshow -T svg -o "$OUT/py_${base}.svg" "$dir") >"$OUT/.pydeps.tmp" 2>"$log"; then
    rm -f "$OUT/.pydeps.tmp" "$log"
    produced=$((produced + 1))
    echo "OK   pydeps $dir -> py_${base}.svg"
  else
    rc=$?
    rm -f "$OUT/.pydeps.tmp"
    failures=$((failures + 1))
    echo "FAIL pydeps $dir exited $rc (log: $log)" >&2
    tail -30 "$log" >&2
  fi
}

TEMP_DIR=""
cleanup() { [ -n "$TEMP_DIR" ] && rm -rf "$TEMP_DIR"; }
trap cleanup EXIT

if [ -z "$CONFIG" ]; then
  for candidate in .dependency-cruiser.cjs .dependency-cruiser.js .dependency-cruiser.json; do
    if [ -f "$REPO/$candidate" ]; then
      CONFIG="$REPO/$candidate"
      break
    fi
  done
fi

if [ -z "$CONFIG" ]; then
  TEMP_DIR=$(mktemp -d)
  CONFIG="$TEMP_DIR/dependency-cruiser.cjs"
  cat >"$CONFIG" <<'EOF'
module.exports = {
  options: {
    doNotFollow: { path: ["node_modules", "dist", "build", "target"] },
    tsPreCompilationDeps: "specify",
    enhancedResolveOptions: {
      extensions: [".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs", ".json"],
    },
  },
};
EOF
elif [ ! -f "$CONFIG" ]; then
  echo "ERROR: --config not found: $CONFIG" >&2
  exit 2
fi

if [ "${#ROOTS[@]}" -eq 0 ]; then
  for candidate in src apps packages libs services; do
    [ -d "$REPO/$candidate" ] && ROOTS+=("$candidate")
  done
  if [ "${#ROOTS[@]}" -eq 0 ] && [ -f "$REPO/package.json" ]; then
    ROOTS=(".")
  fi
fi

js_roots=()
for root in "${ROOTS[@]}"; do
  if [ -e "$REPO/$root" ]; then
    js_roots+=("$root")
  else
    echo "WARN skipping missing JS/TS root: $root" >&2
    warnings=$((warnings + 1))
  fi
done

if [ "${#js_roots[@]}" -gt 0 ] && [ ! -f "$REPO/package.json" ]; then
  echo "WARN JS/TS roots found but package.json is missing; skipping JS/TS graph" >&2
  warnings=$((warnings + 1))
fi

if [ "${#js_roots[@]}" -gt 0 ] && [ -f "$REPO/package.json" ]; then
  if [ -x "$REPO/node_modules/.bin/dependency-cruiser" ]; then
    DC=("$REPO/node_modules/.bin/dependency-cruiser")
  else
    if ! command -v npx >/dev/null 2>&1; then
      echo "FAIL JS/TS graph: npx not found and dependency-cruiser is not installed" >&2
      failures=$((failures + 1))
      DC=()
    else
      DC=(npx --yes dependency-cruiser)
    fi
  fi
  if [ "${#DC[@]}" -gt 0 ]; then
    run_capture "deps-json" "$OUT/deps.json" \
      "${DC[@]}" --config "$CONFIG" -T json "${js_roots[@]}"
    run_capture "deps-dot" "$OUT/deps.dot" \
      "${DC[@]}" --config "$CONFIG" -T dot "${js_roots[@]}"
  fi
fi

if [ "${RECON_SKIP_PYTHON:-0}" != "1" ]; then
  py_files=()
  while IFS= read -r file; do
    [ -n "$file" ] && py_files+=("$file")
  done < <(find "$REPO" -type f -name '*.py' \
    -not -path '*/.git/*' -not -path '*/node_modules/*' -not -path '*/.venv/*' \
    -not -path '*/venv/*' -not -path '*/dist/*' -not -path '*/build/*' \
    -print 2>/dev/null | head -1)
  if [ "${#py_files[@]}" -gt 0 ]; then
    if command -v pydeps >/dev/null 2>&1; then
      PYDEPS=(pydeps)
    elif python3 -c 'import pydeps' >/dev/null 2>&1; then
      PYDEPS=(python3 -m pydeps)
    else
      echo "FAIL Python detected but pydeps is missing; install it with: python3 -m pip install pydeps" >&2
      failures=$((failures + 1))
      PYDEPS=()
    fi
    if [ "${#PYDEPS[@]}" -gt 0 ]; then
      py_dirs=()
      while IFS= read -r dir; do
        [ -n "$dir" ] && py_dirs+=("$dir")
      done < <(find "$REPO" -maxdepth 5 -type f -name '__init__.py' \
        -not -path '*/.git/*' -not -path '*/node_modules/*' -not -path '*/.venv/*' \
        -not -path '*/venv/*' -not -path '*/dist/*' -not -path '*/build/*' \
        -exec dirname {} \; 2>/dev/null | sort -u | head -5)
      for dir in "${py_dirs[@]}"; do
        run_pydeps "${dir#"$REPO"/}"
      done
    fi
  fi
fi

if [ -f "$REPO/go.mod" ]; then
  if command -v go >/dev/null 2>&1; then
    run_capture "go-mod-graph" "$OUT/go_mod_graph.txt" go mod graph
    run_capture "go-deps" "$OUT/go_deps.txt" go list -mod=readonly -deps ./...
  else
    echo "FAIL go.mod found but go is not installed" >&2
    failures=$((failures + 1))
  fi
fi

if [ "$produced" -eq 0 ] && [ "$failures" -eq 0 ]; then
  echo "FAIL no supported JS/TS, Python, or Go project graph was generated" >&2
  failures=$((failures + 1))
fi

echo "--- output: $OUT"
find "$OUT" -maxdepth 1 -type f \
  \( -name 'deps.json' -o -name 'deps.dot' -o -name '*.svg' -o -name 'go_*.txt' \) \
  -exec ls -lh {} + 2>/dev/null || true
echo "graphs=$produced failures=$failures warnings=$warnings"
exit "$((failures > 0 ? 1 : 0))"
