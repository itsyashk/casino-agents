"""Gets one brain per agent from agents.registry, or a local stub brain if that import fails.

The stub is a data-free placeholder so the sim always runs; it is not a model of anyone.
"""
import logging
import random
import zlib

import numpy as np

from agents.brain import Action

log = logging.getLogger("simulation")

DEFAULT_BRAINS = {"baseline": ("Ledger", "char_baseline.png"), "gru": ("Gus", "char_gru.png"),
                  "transformer": ("Ace", "char_transformer.png"), "llm": ("Lou", "char_llm.png"),
                  "llm_deliberate": ("Delia", "char_llm_deliberate.png"),
                  "human_replay": ("Echo", "char_human_replay.png")}
DESIGNS = {"baseline": "Logistic / Markov baseline", "gru": "Small GRU imitation model",
           "transformer": "Transformer", "llm": "Single LLM agent",
           "llm_deliberate": "Structured-deliberation LLM", "human_replay": "Recorded human (replay)"}


class StubBrain:
    """Random small bets, rare quits, passive poker. Used only when the real brain can't load."""
    trained = False

    def __init__(self, key, name):
        self.key, self.name = key, name
        self.rng = random.Random(zlib.crc32(key.encode()))

    def reset(self, game, bankroll):
        pass

    def act(self, obs):
        lg = obs.legal
        if obs.game == "poker":
            to_call, stack = lg.get("to_call", 0), obs.state.get("stack", 0)
            if to_call == 0:
                return Action("check", thought="(stub)")
            return Action("call" if to_call <= 0.1 * stack or self.rng.random() < 0.5 else "fold", thought="(stub)")
        if lg.get("max_bet", 0) < 1 or self.rng.random() < 0.01:
            return Action("quit", thought="(stub) done")
        bets = lg.get("bets") or [b for b in (1, 2, 5, 10) if b <= lg["max_bet"]]
        return Action("bet", self.rng.choice(bets), thought="(stub)")


def load_brains(seed=0):
    """Return (registry_ok, [(key, name, sprite_file, brain)]) for all six agents."""
    try:
        from agents.registry import BRAINS, load_brain
        ok = True
    except Exception as e:   # the registry is written by another team; never let it stop the sim
        log.warning("agents.registry import failed (%s): using stub brains", e)
        BRAINS, load_brain, ok = DEFAULT_BRAINS, None, False
    out = []
    for key, (name, sprite) in BRAINS.items():
        brain = None
        if load_brain:
            try:
                brain = load_brain(key)
            except Exception as e:
                log.warning("load_brain(%r) failed (%s): using stub", key, e)
        if isinstance(getattr(brain, "rng", None), np.random.Generator):
            # load_brain has no seed argument yet; reseed so a --seed run is reproducible
            brain.rng = np.random.default_rng([seed, zlib.crc32(key.encode())])
        out.append((key, name, sprite, brain or StubBrain(key, name)))
    return ok, out
