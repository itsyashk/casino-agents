"""Where things live on disk, resolved from the repo root so any working directory works."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CHECKPOINTS = ROOT / "checkpoints"   # trained models: checkpoints/<game>/<model>.pt (gitignored)
OUTPUTS = ROOT / "outputs"           # metrics JSON + scorecard.md (gitignored)
