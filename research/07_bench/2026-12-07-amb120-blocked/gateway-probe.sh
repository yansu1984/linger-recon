#!/bin/bash
# Re-runnable probe proving the :30000 gateway serves ANY model name from the
# local Qwen3.8-27B sglang process (Dec 8 01:4x CST). Output saved to
# gateway-probe.output.txt next to this script.
cd /home/yansu/workspace/github/linger
KEY=$(grep -E "^TEAMHUB_ONBOARDING_LLM_GATEWAY_API_KEY=" .env | cut -d= -f2)
echo "# probe at $(date -Is)"
echo "## sglang process on :30000"
ps -o pid,lstart,cmd -p "$(ss -tlnp 2>/dev/null | awk '/:30000 /{match($0,/pid=([0-9]+)/,a); print a[1]}' | head -1)"
echo "## /v1/models (only the loaded model is listed)"
curl -s --noproxy '*' -m 10 -H "authorization: Bearer $KEY" http://127.0.0.1:30000/v1/models
echo
for M in qwen3.8-27b openai/gpt-5.6-luna totally-fake-model-xyz; do
  echo "## chat request with model=$M (max_tokens=10)"
  curl -s --noproxy '*' -m 120 -H "authorization: Bearer $KEY" \
    -H "content-type: application/json" \
    -d "{\"model\":\"$M\",\"messages\":[{\"role\":\"user\",\"content\":\"Say OK\"}],\"max_tokens\":10}" \
    http://127.0.0.1:30000/v1/chat/completions | head -c 300
  echo
done
