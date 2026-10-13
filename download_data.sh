#!/usr/bin/env bash
# Download every CasinoAgents dataset into data/. Safe to re-run: anything already present is skipped.
#
#   ./download_data.sh                    # everything (~19 GB disk, poker is ~18 GB of that)
#   ./download_data.sh slots roulette     # only what you name
#   ./download_data.sh small              # everything except poker (~1.1 GB)
#
# Datasets: poker | sessions | roulette | slots | dice | small | all
# Needs: git, curl, python 3. On Windows run it from Git Bash.
# Details and caveats for each dataset: data/<game>/**/SOURCE.md and context/papers.md
set -euo pipefail
cd "$(dirname "$0")"

PY=$(command -v python3 || command -v python) || { echo "python 3 not found"; exit 1; }
want=("${@:-all}")
has() { for w in "${want[@]}"; do [[ $w == "$1" || $w == all || ($w == small && $1 != poker) ]] && return 0; done; return 1; }

# --- Poker: PHH dataset, 21.6M human NLHE hands (HandHQ 2009). ~1.8 GB download, ~18 GB on disk ---
if has poker; then
  echo "== poker: PHH dataset (large, ~18 GB on disk)"
  mkdir -p data/poker/phh-dataset
  [ -d data/poker/phh-dataset/repo/.git ] ||
    git -c core.longpaths=true clone --depth 1 https://github.com/uoftcprg/phh-dataset.git data/poker/phh-dataset/repo
fi

# --- Sessions: Banerjee et al. eCasino blackjack/roulette/slots/dice sessions (OSF). ~1.1 GB, ~20 min ---
# Skips PNGs, model-fitting splits and byte-identical duplicates; drops gaming_id (operator account UUID).
if has sessions; then
  echo "== sessions: Banerjee et al. (OSF)"
  mkdir -p data/sessions
  "$PY" -I - <<'PY'
import csv, json, os, subprocess, urllib.request
P = [('64q29', 'd266b2121b564b628e02e095425549e7', 'banerjee-2026-return'),
     ('u4rdf', '074ec8f00340455a8cea407d8ee373d0', 'banerjee-2026-wager'),
     ('nu4e6', '', 'banerjee-2025-streaks')]
SPLITS = ('data_divided/', 'data-divided/', 'divided_data/')
NOID = ('slots/session_df_eda.csv', 'slots/session_df_cda.csv', 'slots/session_descriptive_df_eda.csv', 'slots/session_descriptive_df_cda.csv')
def get(u, k):
    if k and 'view_only' not in u: u += ('&' if '?' in u else '?') + 'view_only=' + k
    return json.load(urllib.request.urlopen(u))
def walk(u, k):
    while u:
        d = get(u, k)
        for f in d['data']:
            a = f['attributes']
            if a['kind'] == 'folder': yield from walk(f['relationships']['files']['links']['related']['href'], k)
            else: yield a['materialized_path'], a['size'], a['extra']['hashes']['sha256'], f['links']['download']
        u = d['links'].get('next')
seen = set()
for node, key, folder in P:
    files = sorted(walk(f'https://api.osf.io/v2/nodes/{node}/files/osfstorage/', key), key=lambda r: (0 if 'data_preprocessing' in r[0] else 1, r[0]))
    for path, size, sha, url in files:
        if path.lower().endswith('.png') or any(s in path for s in SPLITS) or sha in seen: continue
        seen.add(sha)
        p = f'data/sessions/{folder}' + path.replace(' ', '_')
        noid = p.endswith(NOID)
        if os.path.exists(p) and (os.path.getsize(p) == size or (noid and 'gaming_id' not in open(p, encoding='utf-8').readline())): continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if subprocess.call(['curl', '-sSL', '--retry', '5', '-o', p + '.part', url]): print('FAILED', p); continue
        if noid:
            with open(p + '.part', newline='', encoding='utf-8') as fi, open(p, 'w', newline='', encoding='utf-8') as fo:
                r = csv.reader(fi); w = csv.writer(fo, lineterminator='\n'); h = next(r); k = [i for i, c in enumerate(h) if c != 'gaming_id']
                w.writerow([h[i] for i in k]); [w.writerow([row[i] for i in k]) for row in r]
            os.remove(p + '.part')
        else: os.replace(p + '.part', p)
        print('got', p)
PY
fi

# --- Roulette: Newall et al. RCTs (GitHub). ~10 MB ---
if has roulette; then
  echo "== roulette: Newall 2023 'take time to think'"
  D=data/roulette/newall-2023-take-time-to-think
  if [ ! -f "$D/raw/data/roulette_2022-04-08.csv" ]; then
    T=$(mktemp -d)
    GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/singmann/take_time_to_think_test "$T/repo"
    mkdir -p "$D/raw"
    cp -r "$T/repo/data" "$T/repo/figures" "$T/repo/README.md" "$T/repo/tttt_analysis.Rmd" "$T/repo/tttt_analysis.html" "$D/raw/"
    # keep only the non-identifying participant columns (condition assignment lives here), then delete the original
    "$PY" -I - "$D/raw/data/ProlificID_2022-04-08.csv" "$D/participants_conditions.csv" <<'PY'
import csv, sys
src, dst = sys.argv[1], sys.argv[2]
keep = ["ppt_id", "progress", "correct_captchas", "expt_cond", "gamcare_click", "bonus", "bet_count"]
rows = list(csv.DictReader(open(src, encoding="utf-8")))
with open(dst, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(keep + ["analysed"])
    for r in rows:
        a = (int(r["ppt_id"]) > 3 and r["ppt_id"] not in ("2287", "2309")
             and r["progress"] == "ProlificCompletion" and int(r["correct_captchas"]) >= 2)
        w.writerow([r[k] for k in keep] + [int(a)])
PY
    rm -rf "$T"
  fi
  rm -f "$D"/raw/data/ProlificID_*.csv

  echo "== roulette: Newall 2022 speed-of-play limit"
  D=data/roulette/newall-2022-speed-of-play
  B=https://raw.githubusercontent.com/singmann/roulette_timing/master
  mkdir -p "$D/data"
  for f in data/bets_anon.csv data/participants_anon.csv data/questions_anon.csv README.md; do
    out="$D/$f"; [ "$f" = README.md ] && out="$D/README_upstream.md"
    [ -s "$out" ] || curl -sfL -o "$out" "$B/$f"
  done

  echo "== roulette: Newall 2022 'when the fun stops, stop' (Exp 2)"
  D=data/roulette/newall-2022-fun-stops
  B=https://raw.githubusercontent.com/singmann/gambling_messages_fun_stops/master/e2_roulette_study/data
  mkdir -p "$D/data"
  for f in bets_anon.csv questions_anon.csv "Data Fields.txt" "Data Comments.txt"; do
    [ -s "$D/data/$f" ] || curl -sfL -o "$D/data/$f" "$B/${f// /%20}"
  done
  # drop browser / window / screen size (quasi-identifiers) from the participant file
  if [ ! -s "$D/data/participants_anon.csv" ]; then
    curl -sfL "$B/participants_anon.csv" | "$PY" -I -c '
import csv, sys
r = csv.DictReader(sys.stdin); drop = {"browser", "window_size", "screen_size"}
keep = [c for c in r.fieldnames if c not in drop]
w = csv.DictWriter(open(sys.argv[1], "w", newline="", encoding="utf-8"), keep, extrasaction="ignore")
w.writeheader(); w.writerows(r)' "$D/data/participants_anon.csv"
  fi
fi

# --- Dice: Etheroll real-money bets, Apr-Dec 2017 (Meng & Fu 2020). ~14 MB ---
if has dice; then
  echo "== dice: Etheroll"
  D=data/dice/etheroll; mkdir -p "$D/data"
  B=https://raw.githubusercontent.com/Orangead/Understanding-Risk-Attitudes/master/data
  for f in c1.csv c2.csv c3.csv c4.csv; do
    [ -s "$D/data/$f" ] || curl -sfL -o "$D/data/$f" "$B/$f"
  done
fi

# --- Slots: Palmer, Ferrari & Clark 2024 near-miss experiments (OSF). ~1 MB ---
if has slots; then
  echo "== slots: Palmer 2024 near-miss"
  D=data/slots/palmer-2024-near-miss; mkdir -p "$D"
  for pair in "hm29t|Near-Miss Relications - Data Readme.docx" "kwra8|Study 1a Data.csv" "4v7eh|Study 1b Data.csv" "7zpds|Study 2 Data.csv" "zue6t|Study 3 Data.csv"; do
    id="${pair%%|*}"; f="${pair#*|}"
    [ -s "$D/$f" ] || curl -sfL -o "$D/$f" "https://osf.io/download/$id/"
  done
fi

echo "done -> data/"
