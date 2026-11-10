"""Independent check of the A1 "flip effect" in outputs/analysis/agent_reactions.json.
Plain per-bet loops, no shortcuts. Run: python tests/test_agent_reactions_a1.py"""
import os, sys, json, math, hashlib
os.environ["CUDA_VISIBLE_DEVICES"] = ""
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from analysis import bet_trials as bt

CLASSES = ["stop", "raise", "same", "lower"]


def is_test_player(pid):
    h = hashlib.md5(str(pid).encode()).digest()
    return int.from_bytes(h[1:5], "big") % 100 >= 70


def slog(v):
    return math.copysign(math.log1p(abs(v)), v)


def make_agent(path):
    P = json.load(open(path))
    def apply(x):
        z = [(x[j] - P["mu"][j]) / P["sd"][j] for j in range(5)]
        lg = [sum(P["w"][c][j] * z[j] for j in range(5)) + P["b"][c] for c in range(4)]
        m = max(lg)
        e = [math.exp(v - m) for v in lg]
        s = sum(e)
        return [v / s for v in e]
    return apply


def flip_effect(rows, agent, net_won, net_real, new_session):
    """rows: list of dicts in order (pid, stake, p, trial, real net via net_real, new_session flag).
    Returns mean over test trial bets of 100*(P(won)-P(lost)) per class."""
    total = [0.0] * 4
    count = 0
    prev_pid = None
    run = 0.0   # sum of net results of earlier bets in the session
    k = 0       # bets so far in the session (before this one)
    for r in rows:
        if r["pid"] != prev_pid or new_session(r):
            run, k = 0.0, 0
        prev_pid = r["pid"]
        k += 1
        if r["trial"] and is_test_player(r["pid"]):
            out = {}
            for won in (1.0, 0.0):
                net = net_won(r) if won else -r["stake"]
                x = [won, math.log1p(r["stake"]), r["p"], slog(run + net), math.log1p(k)]
                out[won] = agent(x)
            for c in range(4):
                total[c] += 100 * (out[1.0][c] - out[0.0][c])
            count += 1
        run += net_real(r)
    return [t / count for t in total], count


def rows_E():
    f, _ = bt.etheroll(full=True)
    f = f[f["res"].isin(["won", "lost"])]
    rows = []
    last_t = {}
    for pid, p, res, bet, t, trial, lab in zip(f["pid"], f["p"], f["res"], f["bet"], f["t"], f["trial"], f["labelled"]):
        new = pid not in last_t or (t - last_t[pid]) > 1800
        last_t[pid] = t
        rows.append(dict(pid=pid, p=p, stake=bet, won=(res == "won"), trial=bool(trial and lab), new=new))
    return rows


def rows_N():
    f = bt.lab(full=True)[0]
    return [dict(pid=pid, p=p, stake=s, ret=ret, n=n, trial=bool(tr), new=False)
            for pid, p, s, ret, n, tr in zip(f["pid"], f["p"], f["stake"], f["ret"], f["n"], f["trial"])]


def test_a1_flip():
    ref = json.load(open(os.path.join(ROOT, "outputs/analysis/agent_reactions.json")))["agents"]["A1"]
    diffs = []
    for name in ("E", "N"):
        agent = make_agent(os.path.join(ROOT, f"outputs/cache/agent_reactions_a1_{name}.json"))
        rows = rows_E() if name == "E" else rows_N()
        if name == "E":
            net_won = lambda r: r["stake"] * (0.99 / r["p"] - 1)
            net_real = lambda r: net_won(r) if r["won"] else -r["stake"]
        else:
            net_won = lambda r: r["stake"] * (36 / r["n"] - 1)
            net_real = lambda r: r["ret"] - r["stake"]
        # session break: E by a flag precomputed above, N only at a new player
        eff, n = flip_effect(rows, agent, net_won, net_real, lambda r: r["new"])
        print(name, "test trial bets:", n)
        for c in (0, 1, 3):
            want = ref[name]["eff"]["all"][CLASSES[c]]["effect"]
            diffs.append(abs(eff[c] - want))
            print(f"  {CLASSES[c]}: mine {eff[c]:.4f} file {want:.4f}")
    worst = max(diffs)
    verdict = f"A1 flip check: max abs difference {worst:.3f} points over {len(diffs)} numbers, " + ("PASS" if worst <= 0.1 else "FAIL")
    os.makedirs(os.path.join(ROOT, "outputs/cache"), exist_ok=True)
    open(os.path.join(ROOT, "outputs/cache/agent_reactions_a1_check.txt"), "w").write(verdict + "\n")
    print(verdict)
    assert worst <= 0.1, verdict


if __name__ == "__main__":
    test_a1_flip()
