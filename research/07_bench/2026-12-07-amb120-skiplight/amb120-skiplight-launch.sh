#!/bin/bash
# Launcher for the feasible-subset run (recon-kit H-6 legacy, 2026-12-08).
# Why this subset: on HEAD 5d3a4d33 with the local sglang gateway (:30000,
# started Dec 7 06:46), conv-26 nightly wiki generation runs away and hits the
# 15-minute STEP_TIMEOUT_MS twice per night (agent-wiki-backend.ts:L104),
# i.e. ~35-40 min/night -> 19 nights ~11-12 h, full amb120 (272 nights) days.
# The product arm therefore stays NOT_RUN tonight. This run measures the
# retrieval-only arms (search, none) on locomo-amb120-sub12 (12 questions,
# conv-26, includes all seven validate7 cases) x 3 rounds with --skip-nightly.
# Model honesty: the gateway serves ANY model name from local Qwen3.8-27B
# (probe: /v1/models lists only qwen3.8-27b; a fake name returns qwen output),
# so both answering and judging use the real name qwen3.8-27b; the judge is
# NOT independent (no external key or network available).
cd /home/yansu/workspace/github/linger/apps/node-services
export NO_PROXY=localhost,127.0.0.0/8,::1
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy
export TZ=Asia/Shanghai
R=.local/memory-benchmark/runs
date -Is > $R/amb120-skiplight.start.iso
/usr/bin/time -v node --env-file=../../.env --import tsx \
  scripts/memory-benchmark/run.ts \
  --plan locomo-amb120-sub12 \
  --out $R/amb120-skiplight \
  --database-url postgresql://postgres@127.0.0.1:54420/memory_benchmark \
  --arms search,none --rounds 3 --skip-nightly --concurrency 8 \
  --model qwen3.8-27b --judge-model qwen3.8-27b \
  > $R/amb120-skiplight.run.log \
  2> $R/amb120-skiplight.time.log
echo "EXIT=$?" >> $R/amb120-skiplight.time.log
date -Is > $R/amb120-skiplight.end.iso
