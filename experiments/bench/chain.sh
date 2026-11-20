#!/usr/bin/env bash
# Run a command in growing steps (N = 2, 4, ...) so a short deadline never needs a kill. Both Slot Bench (games g)
# and Casino Bench (sessions j) play game-major, so each finished step is a balanced result. A step starts only if
# (time of the last step x F/10, default 1.3) still fits before the deadline. Restart-safe: finished games are skipped.
#   bash experiments/bench/chain.sh 21:55 'cmd that reads $N' 2 4 6 8 10
cd "$(dirname "$0")/../.."
dl=$(date -d "$1" +%s); cmd=$2; shift 2; last=0
for n in "$@"; do
  now=$(date +%s)
  if [ $((now + last * ${F:-13} / 10)) -ge "$dl" ]; then echo "SKIP N=$n and later: no time (step takes ~${last}s)"; break; fi
  echo "=== N=$n $(date +%T)"; N=$n bash -c "$cmd" || echo "FAILED N=$n"; last=$(( $(date +%s) - now ))
done
echo "chain done $(date +%T)"
