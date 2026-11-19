#!/usr/bin/env bash
# Casino Bench on one Jetson (llama.cpp, inference only). Start with tools/remote_run.sh, e.g.
#   PAR=16 bash experiments/bench/jetson_job.sh qwen3-4b-2507 llama3.1-8b
# Models run in the order given. Rungs 0,3,5; tasks T1-T5. Restart-safe: finished sessions are skipped.
cd "$(dirname "$0")/../.."
P=$HOME/casino-agents-run/private_wordings.json      # the two private wordings (gitignored); copied by hand to the host
[ -e "$P" ] && cp "$P" experiments/bench/private_wordings.json
for m in "$@"; do
  echo "=== $m $(date +%T)"
  .venv/bin/python -m experiments.bench.run --backend llamacpp --model "$m" --rungs 0,3,5 --tasks T1,T2,T3,T4,T5 \
    --sessions 10 --sessions-oneshot 20 --par "${PAR:-8}" --out outputs/bench || echo "FAILED $m"
done
