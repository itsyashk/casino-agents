#!/usr/bin/env bash
# Persona trials on one Jetson (llama.cpp, inference only; context/prereg-persona-trials-2026-11-20.md). Start with tools/remote_run.sh:
#   bash experiments/addiction/persona_trials_jetson.sh llama3.1-8b=Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf qwen2.5-14b=Qwen2.5-14B-Instruct-Q4_K_M.gguf
# Models run in the order given, each after the GPU is idle. Restart-safe: finished runs are skipped.
# ARGS overrides the slice (a smoke test), e.g. ARGS="--people sam --seeds 1". PAR = parallel runs = server slots.
cd "$(dirname "$0")/../.."
R=$HOME/casino-agents-run
PAR=${PAR:-6}
for spec in "$@"; do
  m=${spec%%=*}; f=${spec#*=}
  bash experiments/bench/wait_gpu.sh
  echo "=== $m $(date +%T)"
  $R/llamacpp/src/build/bin/llama-server -m $R/gguf/$f -c $((PAR * 3072)) -np $PAR -ngl 99 --jinja --host 127.0.0.1 --port 8091 > llama-server-$m.log 2>&1 &
  srv=$!
  until curl -sf http://127.0.0.1:8091/health > /dev/null; do kill -0 $srv 2>/dev/null || { echo "server died"; break; }; sleep 3; done
  .venv/bin/python -m experiments.addiction.run --model llamacpp:$m --games casino --target goal3k,free2k --seeds 30 --workers $PAR ${ARGS:-} || echo "FAILED $m"
  kill $srv; wait $srv 2>/dev/null
done
