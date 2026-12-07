#!/usr/bin/env bash
# Run a job on a lab Jetson: sync this working tree (with uncommitted changes), start it in tmux, log remotely.
# Rules and host roles: CLAUDE.md "Remote compute". Run from Git Bash at the repo root.
#
#   tools/remote_run.sh HOST JOB 'command'        start (e.g. '.venv/bin/python -m experiments.pace')
#   tools/remote_run.sh HOST JOB --status         running or finished, plus the last log lines
#   tools/remote_run.sh HOST JOB --fetch PATH     copy PATH (relative to the job dir) to outputs/remote/JOB/
#
# Each job gets ~/casino-agents-run/jobs/JOB on the host. data/ and .venv link to the shared copies in
# ~/casino-agents-run when they exist. Shared-host queue: refuses to start while ~/drone_rl/BUSY exists,
# unless REMOTE_FORCE=1 (only for light, short jobs). Refuses when available RAM < REMOTE_MIN_GB (default 16).
set -euo pipefail
host=$1 job=$2; shift 2
base='~/casino-agents-run'; dir="$base/jobs/$job"

case "${1:-}" in
  --status) ssh "$host" "tmux has-session -t '$job' 2>/dev/null && echo running || echo finished; tail -n 20 $dir/job.log"; exit ;;
  --fetch)  mkdir -p "outputs/remote/$job"; ssh "$host" "cd $dir && tar cf - '$2'" | tar xf - -C "outputs/remote/$job"
            echo "fetched to outputs/remote/$job/$2"; exit ;;
esac

# preflight: reachable, free RAM / disk / load, nothing of ours already running under this name, shared-host queue
ssh -o ConnectTimeout=8 "$host" "free -g | awk 'NR==2{print \"RAM free/avail GB:\", \$4, \$7}'; df -h ~ | awk 'NR==2{print \"disk free:\", \$4}'; uptime"
avail=$(ssh "$host" "free -g | awk 'NR==2{print \$7}'")
if [ "$avail" -lt "${REMOTE_MIN_GB:-16}" ]; then echo "$host: only ${avail} GB available (< ${REMOTE_MIN_GB:-16}). One GPU job per Jetson; wait."; exit 1; fi
if ssh "$host" "tmux has-session -t '$job' 2>/dev/null"; then echo "tmux session '$job' already running on $host"; exit 1; fi
if [ "${REMOTE_FORCE:-0}" != 1 ] && ssh "$host" "test -e ~/drone_rl/BUSY"; then
  echo "$host: ~/drone_rl/BUSY exists (another project is busy). Wait, or REMOTE_FORCE=1 for a light job."; exit 1
fi

cd "$(git rev-parse --show-toplevel)"
git ls-files -c -o --exclude-standard -z | grep -zv -E '^(assets|data|outputs|checkpoints)/' \
  | tar --null --ignore-failed-read -T - -cf - \
  | ssh "$host" "mkdir -p $dir/outputs && tar xf - -C $dir && for x in data .venv; do [ -e $base/\$x ] && ln -sfn $base/\$x $dir/\$x; done; true"
printf 'cd %s\n( %s ) > job.log 2>&1\necho "exit=$?" >> job.log\n' "$dir" "$*" | ssh "$host" "cat > $dir/run.sh"
ssh "$host" "tmux new-session -d -s '$job' 'bash $dir/run.sh'"
echo "started on $host in tmux '$job' at $dir"
echo "status:  tools/remote_run.sh $host $job --status"
echo "attach:  ssh -t $host tmux attach -t $job      fetch: tools/remote_run.sh $host $job --fetch outputs"
