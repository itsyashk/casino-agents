"""Entry point: `python -m simulation` opens the casino window; `--headless` runs without one."""
import argparse
import logging


def main():
    ap = argparse.ArgumentParser(prog="python -m simulation")
    ap.add_argument("--headless", action="store_true", help="no window; write logs to outputs/sim/")
    ap.add_argument("--rounds", type=int, default=500, help="headless: number of steps")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--frames", type=int, default=0, help="window: quit after N frames (smoke test)")
    ap.add_argument("--speed", type=float, default=1.0, help="window: starting sim speed")
    ap.add_argument("--scorecard", choices=["slots", "roulette", "blackjack", "poker"],
                    help="window: start with the scorecard overlay open on this game's page")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if args.headless:
        from .headless import run
        run(args.rounds, args.seed)
    else:
        from .app import run
        run(args.seed, args.frames, args.speed, args.scorecard)


if __name__ == "__main__":
    main()
