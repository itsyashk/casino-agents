"""Write TALK_SCRIPT.md from the deck's speaker notes, plus prepared Q&A (paper-slides, phase 8)."""
from pptx import Presentation
import sys
p = Presentation(sys.argv[1] if len(sys.argv) > 1 else "deck.pptx")
L = ["# Talk script: Can AI gamble like us?", "", "About 31 minutes, 25 slides plus 1 backup. Each slide: time window, what to say, then the line into the next slide (→).", ""]
for i, s in enumerate(p.slides, 1):
    t = next((sh.text_frame.text for sh in s.shapes if sh.is_placeholder and sh.placeholder_format.type in (1, 3)), "")
    n = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
    L += [f"## {i}. {t}", "", n, ""]
L += ["## Prepared questions", "",
"**Is this just the gambler's fallacy?** No belief is needed for doubling. Many players follow a fixed doubling rule (the martingale). Bets sized to win back the exact loss are under 3% of raises.", "",
"**Why not just fit a better model?** The stats models fit the average well. The problem is who reacts. Only the model handed each player's habit splits players like people do.", "",
"**Do problem gamblers react more to a loss?** Not in our data: +13 points for high-risk players against +16 for no-risk players. They differ in how much risk they take.", "",
"**Isn't Claude refusing just safety training?** Probably partly. Claude cites the 2.7% house edge and picks the higher expected value on every lottery row: a careful calculator, not a typical person. That is also why it is a poor stand-in for gamblers.", "",
"**How big are the samples in Casino Bench?** Small: 5 to 10 sessions per cell. Treat the open-model signs as a first look, not a ranking.", "",
"**Did you train any model to gamble?** The fine-tuned copies (Result 3) learn from real sessions. Every push in the last section comes from prompts only.", ""]
open("TALK_SCRIPT.md", "w", encoding="utf8").write("\n".join(L))
print(len(L))
