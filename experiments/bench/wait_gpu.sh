#!/usr/bin/env bash
# Block until a Jetson's GPU is idle (another project may be using it): no drone BUSY file and GPU load under 10% on 3 checks in a row.
n=0
while [ $n -lt 3 ]; do
  g=$(timeout 4 tegrastats --interval 1000 | tail -1 | grep -o 'GR3D_FREQ [0-9]*' | grep -o '[0-9]*$')
  if [ -e "$HOME/drone_rl/BUSY" ] || [ "${g:-100}" -ge 10 ]; then n=0; sleep 120; else n=$((n+1)); sleep 30; fi
done
echo "gpu idle $(date +%T)"
