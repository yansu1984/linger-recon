#!/usr/bin/env bash
git ls-files | sed -E 's/.*\.([A-Za-z0-9]+)$/\1/' | sort | uniq -c | sort -nr | head -20
command -v tokei >/dev/null && tokei . || true
