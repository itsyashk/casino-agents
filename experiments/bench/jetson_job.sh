#!/usr/bin/env bash
# Casino Bench on one Jetson (llama.cpp, inference only). Start with tools/remote_run.sh, e.g.
#   PAR=16 bash experiments/bench/jetson_job.sh qwen3-4b-2507 llama3.1-8b
# Models run in the order given. Default slice: rungs 0,3,5; tasks T1-T5. Restart-safe: finished sessions are skipped.
# Override the slice with ARGS (a smoke test), e.g. ARGS="--tasks T4,T5 --rungs 0 --sessions 2" OUT=outputs/smoke.
# Two files are not in git and are copied by hand to ~/casino-agents-run on each host: private_wordings.json (the two
# private wordings) and flip_items.jsonl (T5 items, from outputs/cache/addiction_ft/in).
cd "$(dirname "$0")/../.."
R=$HOME/casino-agents-run
[ -e "$R/private_wordings.json" ] && cp "$R/private_wordings.json" experiments/bench/private_wordings.json
mkdir -p outputs/cache/addiction_ft/in && cp "$R/flip_items.jsonl" outputs/cache/addiction_ft/in/
for m in "$@"; do
  echo "=== $m $(date +%T)"
  .venv/bin/python -m experiments.bench.run --backend llamacpp --model "$m" --par "${PAR:-8}" --out "${OUT:-outputs/bench}" \
    ${ARGS:---rungs 0,3,5 --tasks T1,T2,T3,T4,T5 --sessions 10 --sessions-oneshot 20} || echo "FAILED $m"
done
