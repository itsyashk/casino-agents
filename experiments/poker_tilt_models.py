"""Do models that fit poker choices also reproduce human tilt? (ticket #38)

Human target: analysis/poker_tilt.py. In equity-matched heads-up all-ins, players who had the opponent covered
and lost play looser in their next hands than those who won. Here the trained poker transformer
(agents/poker, fit by imitation on training players and days) is replayed, teacher-forced, on the same
held-out post-shock hands (players in buckets 90-99 or days >= 20, the poker model's test split).

Per later hand of the covered player we take their first preflop decision:
  vol = put money in voluntarily (call or raise), raise = raised.
Human = what they did. Model = the transformer's predicted chance, given exactly what the player could see.
"Model, no memory" = the same, with the 8 own-results features reset to "new session". It shows how much of the
model's effect comes from knowing it just lost, and how much from mechanics (stack, table size, position).
Effect = loser minus winner at matched equity (analysis.tilt_report.estimate), 95% CI = player bootstrap.

    python -m experiments.poker_tilt_models --files-per-folder 256   # extract (~35% of files, resumable)
    python -m experiments.poker_tilt_models --report                 # predict + outputs/poker_tilt_models.md
"""
import argparse
import glob
import os
import zlib
from multiprocessing import Pool

import numpy as np

from agents.poker import preprocess as pp
from analysis import poker_tilt as pt

KEPT = ["ABS", "FTP", "PS"]     # sites that pass the calibration check in outputs/analysis/poker_tilt.md
BIG = 50
OUT = os.path.join(pt.ROOT, "outputs", "analysis", "tilt_models_rows")
NEW_SESSION = [0.0] * 7 + [1.0]


def clean_legal(f):
    """Legal-action bits rebuilt from what the player sees (the stored bits also mark the true label)."""
    return (0b101 if f[3] > 0 else 0b010) | (0b1111111000 if f[0] > f[3] else 0)


def first_preflop(rows, n):
    """{seat: decision row} for each seat's first preflop decision in one hand."""
    seat = {pp.pos_code(i, n): i for i in range(n)}
    out = {}
    for floats, ints, toks, cls, _legal, *rest in rows:
        k = seat[ints[0]]
        if ints[2] == 0 and k not in out:
            out[k] = (floats, ints, toks, cls, clean_legal(floats), *rest)
    return out


def process(task):
    site, stake, files, core, out_path = task
    if os.path.exists(out_path):
        return out_path, 0
    seen, tables, events, state = set(), {}, [], {}
    for fi, f in enumerate(files):
        for h in pt.read_hands(f):
            hid = h.get("hand")
            if hid is None or hid in seen:
                continue
            seen.add(hid)
            try:
                summ, ev = pt.parse(h)
                rows = []
                pp.replay(h, site, state, rows)
            except (KeyError, ValueError, IndexError):
                continue
            if summ is None:
                continue
            summ["hid"], summ["dec"] = len(seen), first_preflop(rows, len(summ["names"]))
            tables.setdefault(h.get("table", "?"), []).append(summ)
            if ev and core[0] <= fi < core[1] and ev["s_bb"] >= BIG:
                events.append((h.get("table", "?"), summ, ev))
    for hs in tables.values():
        hs.sort(key=lambda s: (s["t"], s["hid"]))
    pos = {id(s): i for hs in tables.values() for i, s in enumerate(hs)}
    ev_rows, dec_ev, dec_k, decs = [], [], [], []
    for table, summ, ev in events:
        for side in (0, 1):
            name = summ["names"][ev["seats"][side]]
            pid = zlib.crc32(f"{site}:{name}".encode())
            if not ev["covers"][side] or not (pid % 100 >= 90 or summ["day"] >= 20):
                continue
            hs, j, t_last, k = tables[table], pos[id(summ)] + 1, summ["t"], 0
            while j < len(hs) and k < pt.WINDOW and hs[j]["t"] - t_last <= pt.GAP:
                if name in hs[j]["names"]:
                    k, t_last = k + 1, hs[j]["t"]
                    d = hs[j]["dec"].get(hs[j]["names"].index(name))
                    if d:
                        dec_ev.append(len(ev_rows)); dec_k.append(k); decs.append(d)
                j += 1
            ev_rows.append([pid, ev["eq"][side], ev["lost"][side], ev["s_bb"], stake, summ["day"], pt.SITES.index(site)])
    arr = pp.to_arrays(decs) if decs else {}
    np.savez(out_path, ev=np.array(ev_rows, np.float64).reshape(-1, 7), dec_ev=np.array(dec_ev, np.int64),
             dec_k=np.array(dec_k, np.int8), **arr)
    return out_path, len(ev_rows)


def predict(d, ckpt, notilt=False, batch=8192):
    import torch
    from agents.poker.model import PokerNet, legal_mask
    dev = "cpu"                     # never the laptop GPU; heavy GPU work goes to the lab Jetson
    ck = torch.load(ckpt, map_location=dev, weights_only=True)
    model = PokerNet(**ck["config"]).to(dev).eval()
    model.load_state_dict(ck["model"])
    floats = d["floats"].astype(np.float32)
    if notilt:
        floats[:, 9:17] = NEW_SESSION
    out = []
    with torch.no_grad():
        for i in range(0, len(floats), batch):
            s = slice(i, i + batch)
            lg = model(torch.from_numpy(floats[s]).to(dev), torch.from_numpy(d["ints"][s]).to(dev).long(),
                       torch.from_numpy(d["hist"][s]).to(dev).long(),
                       legal_mask(torch.from_numpy(d["legal"][s].astype(np.int32)).to(dev)))
            out.append(lg.softmax(1).cpu().numpy())
    return np.concatenate(out)


def report(ckpt):
    from analysis.tilt_report import estimate, fmt
    parts = [np.load(f) for f in sorted(glob.glob(os.path.join(OUT, "*.npz"))) if "floats" in np.load(f)]
    off = np.cumsum([0] + [len(p["ev"]) for p in parts])[:-1]
    ev = np.concatenate([p["ev"] for p in parts])
    d = {k: np.concatenate([p[k] for p in parts]) for k in ("floats", "ints", "hist", "legal", "label")}
    dec_ev = np.concatenate([p["dec_ev"] + o for p, o in zip(parts, off)])
    dec_k = np.concatenate([p["dec_k"] for p in parts])
    src = {"human": None, "model": predict(d, ckpt), "model, no memory of results": predict(d, ckpt, notilt=True)}
    ed = dict(pid=ev[:, 0], equity=ev[:, 1], lost=ev[:, 2])
    sel = np.ones(len(ev), bool)
    lines = ["# Do poker models reproduce human tilt? (ticket #38)\n",
             f"{len(ev):,} covered players in held-out all-ins (S >= {BIG} BB, sites {', '.join(KEPT)}, players in buckets "
             f"90-99 or days >= 20), {len(dec_ev):,} later hands with a preflop decision. Teacher-forced: the model sees "
             "exactly what the player saw. vol = first preflop action puts money in voluntarily; raise = it is a raise. "
             "Effect = loser minus winner (points), equity-matched, 95% CI = player bootstrap.\n",
             "| window | metric | human | model | model, no memory of results | human - model | winners' level: human / model |",
             "|---|---|---|---|---|---|---|"]
    for lo, hi in ((1, 20), (1, 5), (6, 10), (11, 20)):
        w = (dec_k >= lo) & (dec_k <= hi)
        for metric, cut in (("vol", 2), ("raise", 3)):
            cells, level, ys = [], [], []
            for name, p in src.items():
                x = (d["label"] >= cut).astype(float) if p is None else p[:, cut:].sum(1)
                y = np.bincount(dec_ev[w], x[w], len(ev)) / np.maximum(np.bincount(dec_ev[w], minlength=len(ev)), 1)
                y[np.bincount(dec_ev[w], minlength=len(ev)) == 0] = np.nan
                r = estimate(y, ed, sel)
                cells.append(fmt(r)); level.append(f"{100 * r['won_mean']:.1f}"); ys.append(y)
            cells.append(fmt(estimate(ys[0] - ys[1], ed, sel)))
            lines.append(f"| hands {lo}-{hi} | {metric} | " + " | ".join(cells) + f" | {level[0]} / {level[1]} |")
    text = "\n".join(lines) + "\n"
    path = os.path.join(pt.ROOT, "outputs", "poker_tilt_models.md")
    open(path, "w", encoding="utf-8").write(text)
    print(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files-per-folder", type=int, default=0, help="0 = all files")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--ckpt", default=os.path.join(pt.ROOT, "checkpoints", "poker", "best.pt"))
    a = ap.parse_args()
    if a.report:
        return report(a.ckpt)
    os.makedirs(a.out, exist_ok=True)
    tasks = [t for t in pt.make_tasks(a.files_per_folder, 16, a.out) if t[0] in KEPT]
    print(f"{len(tasks)} tasks -> {a.out}", flush=True)
    with Pool(a.workers) as pool:
        for i, (path, n) in enumerate(pool.imap_unordered(process, tasks), 1):
            print(f"[{i}/{len(tasks)}] {os.path.basename(path)}: {n} events", flush=True)


if __name__ == "__main__":
    main()
