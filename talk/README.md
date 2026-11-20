# Talk deck: Can AI gamble like us?

30-minute talk, Humans vs AI. Built with the academic-pptx, paper-slides and scientific-slides skills: action titles, one finding per slide, native charts, speaker notes and a talk script.

- `deck.pptx`: the slides, with speaker notes.
- `TALK_SCRIPT.md`: what to say on each slide, timing, and prepared questions.
- `SLIDE_OUTLINE.md`: the approved outline.

Rebuild (about 1 min):

1. `npm install` in this folder.
2. `node icons.js` draws `icons/*.png`.
3. `NODE_PATH=node_modules PPTX_SKILL=<pptx skill folder> node build.js deck.pptx`.
4. Check: `powershell -File render.ps1 -deck <full path to deck.pptx> -out <folder>`, then `python grid.py <folder>`.

Numbers come from `data/deck_data.json` (`dump_data.py`, from `paper/make_figures.py` and the scored reports) and `data/hist.json` (`hist_data.py`, binned shares only; the per-bet ratios stay local).
