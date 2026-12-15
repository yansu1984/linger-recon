#!/bin/bash
# Launcher for the amb120 product/search ablation (recon-kit H-6 legacy run).
# Attempt 1 (full amb120, 272 nights, nightly-concurrency 4, gpt-5.6-luna):
#   stopped at 44 min; ~20 min/night -> >20 h. Infeasible.
# Attempt 2 (--limit 63, gpt): stopped; plan interleaves histories so --limit
#   still prepared all 10. ~15 min/night with 8 streams; gateway-bound.
# Attempt 3 (sub17 plan, gpt): stopped at 23 min; ~6 nights/h ceiling.
# Attempt 4 (this): qwen3.8-27b for preparation+answering (local sglang,
#   ~40 s/2k-token call vs 77-197 s for the gpt route), gpt-5.6-luna as an
#   INDEPENDENT judge. Fresh state (attempt-1..3 nights were gpt-prepared).
#   Plan locomo-amb120-sub12 = conv-26 only (12 questions, 19 nights, includes
#   all seven locomo-validate7 cases).
cd /home/yansu/workspace/github/linger/apps/node-services
export NO_PROXY=localhost,127.0.0.0/8,::1
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy
export TZ=Asia/Shanghai
R=.local/memory-benchmark/runs
date -Is > $R/amb120-qwen-sub12.start.iso
/usr/bin/time -v node --env-file=../../.env --import tsx \
  scripts/memory-benchmark/run.ts \
  --plan locomo-amb120-sub12 \
  --out $R/amb120-qwen-sub12 \
  --database-url postgresql://postgres@127.0.0.1:54420/memory_benchmark \
  --arms product,search --rounds 3 --nightly-concurrency 2 --concurrency 8 \
  --model qwen3.8-27b --judge-model openai/gpt-5.6-luna \
  > $R/amb120-qwen-sub12.run.log \
  2> $R/amb120-qwen-sub12.time.log
echo "EXIT=$?" >> $R/amb120-qwen-sub12.time.log
date -Is > $R/amb120-qwen-sub12.end.iso
