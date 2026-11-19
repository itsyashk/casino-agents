#!/bin/bash
# Babak job wrapper: ./experiments/llm/rl_addiction_job.sh JOB [args for rl_addiction_remote.py]
# Retries after a crash (waits for 16 GB free first, gives up after 4 tries) and kills our python if free memory drops under 5 GB.
J=$1; shift
A=$HOME/casino-agents-run
export HF_HOME=$A/hf HF_HUB_OFFLINE=1
( while tmux has-session -t "=$J" 2>/dev/null; do
    a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
    if [ "$a" -lt 5120 ] && pkill -f rl_addiction_remote.py; then echo "$(date) GUARD killed rl_addiction_remote.py, MemAvailable ${a} MB"; sleep 60; fi
    sleep 5
  done ) &
for i in 1 2 3 4; do
  .venv/bin/python -m experiments.llm.rl_addiction_remote "$@" && break
  echo "attempt $i failed; waiting for 16 GB"
  while [ $(free -g | awk 'NR==2{print $7}') -lt 16 ]; do sleep 60; done
done
