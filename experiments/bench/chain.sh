#!/usr/bin/env bash
# Run a command in steps, one per argument (N = 2, 4, ... or a model name), so a short deadline never needs a kill.
# A step starts only if (the longest step so far x F/10, default 1.3) still fits before the deadline; a step that
# does not fit is skipped and the next one is tried. Restart-safe: finished games are skipped.
#   bash experiments/bench/chain.sh 21:55 'cmd that reads $N' 2 4 6 8 10
cd "$(dirname "$0")/../.."
dl=$(date -d "$1" +%s); cmd=$2; shift 2; mx=900; first=1   # before any step has run, assume 15 min: the first step must fit too
for n in "$@"; do
  now=$(date +%s)
  if [ $((now + mx * ${F:-13} / 10)) -ge "$dl" ]; then echo "SKIP N=$n: no time (longest step ~${mx}s)"; continue; fi
  echo "=== N=$n $(date +%T)"; N=$n bash -c "$cmd" || echo "FAILED N=$n"
  d=$(( $(date +%s) - now )); if [ $first = 1 ] || [ $d -gt $mx ]; then mx=$d; fi; first=0
  echo "step N=$n took ${d}s"
done
echo "chain done $(date +%T)"
