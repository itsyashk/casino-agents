"""Every brain the simulation can seat, by key. load_brain(key) never raises for missing
checkpoints, data or API keys: it falls back to the data-free default policy (trained = False)."""
from agents.brain import Brain
from agents.fallback import FallbackBrain

# key -> (display name, sprite in assets/)
BRAINS = {
    "baseline": ("Ledger", "char_baseline.png"),
    "gru": ("Gus", "char_gru.png"),
    "transformer": ("Ace", "char_transformer.png"),
    "llm": ("Lou", "char_llm.png"),
    "llm_deliberate": ("Delia", "char_llm_deliberate.png"),
    "human_replay": ("Echo", "char_human_replay.png"),
}

# which trained models drive each house-game brain (lowest validation NLL wins per game)
MODEL_BRAINS = {"baseline": ["markov", "logistic"], "gru": ["gru"], "transformer": ["transformer"]}


def _make(key: str, name: str):
    if key in MODEL_BRAINS:
        from agents.house_brain import ModelBrain
        return ModelBrain(key, name, MODEL_BRAINS[key])
    if key == "human_replay":
        from agents.replay_brain import ReplayBrain
        return ReplayBrain()
    if key == "llm":
        from agents.llm.single import SingleLLMBrain
        return SingleLLMBrain()
    if key == "llm_deliberate":
        from agents.llm.deliberate import DeliberateLLMBrain
        return DeliberateLLMBrain()


def load_brain(key: str) -> Brain:
    if key not in BRAINS:
        raise KeyError(f"unknown brain {key!r}; choose from {list(BRAINS)}")
    name = BRAINS[key][0]
    try:
        brain = _make(key, name)
    except Exception:
        return FallbackBrain(key, name)
    brain.key, brain.name = key, name
    if not hasattr(brain, "trained"):
        brain.trained = True
    return brain
