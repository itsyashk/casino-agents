# Camerer-style notes for the paper

What I saw in five recent papers by Colin Camerer and co-authors. These are my own observations, not rules he wrote down. Counts are rough (hand-run script on the PDF text, so citation years can inflate the number counts).

## Papers read

1. Chapman, Snowberg, Wang, Camerer (2025). "Looming Large or Seeming Small? Attitudes Towards Losses in a Representative Sample." Review of Economic Studies 92(5), 2893-2922. Open access: https://doi.org/10.1093/restud/rdae093 (also NBER w30243).
2. Henning, Ojha, Spoon, Han, Camerer (2025). "LLM Agents Do Not Replicate Human Market Traders: Evidence from Experimental Finance." arXiv:2502.15800v3. https://arxiv.org/abs/2502.15800
3. Henning and Camerer (2026). "Synthetic AI Agents for Experimental Social Science." EPiC Series in Technology 3, 77-84 (AI for Accelerated Research Symposium). https://easychair.org/publications/paper/blxq
4. Hausladen, Knott, Camerer, Perona (2025). "Social Perception of Faces in a Vision-Language Model." ACM FAccT 2025. https://arxiv.org/abs/2408.14435
5. Jackson et al., including Camerer (2025). "AI Behavioral Science: A Framework and Agenda." arXiv:2509.13323. https://arxiv.org/abs/2509.13323 (a 19-author agenda paper; I used it only for the framing and abstract).

Caveat: only paper 1 is mostly in Camerer's own voice on a core behavioral-economics topic. Papers 2 to 4 have another first author. The Google Scholar list showed other recent work (for example the hypothetical-nudges paper, Communications Psychology 2025) that I did not read.

## How the abstract is built

- One paragraph, about 100 to 200 words. No heading, no motivation sentence in most of them.
- The Looming abstract starts with "We measure ..." and goes straight to "We find ...". The markets abstract has: what we compare, what we run, what we find, why it matters. The faces abstract says "Our main findings are three. First, ... Second, ... Third, ..."
- Only the headline numbers appear (a share, a sample size, a range such as 70-90%). No test statistics, no intervals.

## How the introduction is built

- Opening: one or two short paragraphs. State the standard idea in the field, then say why it may be wrong or incomplete. The markets paper uses four paragraphs of about 90 words each and no numbers at all.
- The main result comes early, usually in the first sentence of the second or third paragraph ("We find that around 50% ...").
- Looming then shows one simple picture (one lottery choice, one figure) before any model. The reader sees the finding before the method.
- A short "Contributions" paragraph or a numbered list of findings follows. Then a map of the paper, or none.
- Related work is short (three paragraphs in the markets paper, one subsection in Looming). The long review goes to an appendix.
- Total: 4 to 6 paragraphs before the first section.

## Numbers

- Prose: one headline number per claim, usually a rounded percent ("around 50%", "60% versus 28%"). Looming's intro has more numbers than I expected (about 6 to 9 per paragraph by my count, mostly sample sizes and shares). The LLM papers have fewer (0 to 3 in intro paragraphs; most numbers are in tables).
- Tables hold the exact values with a "Notes" line under them that defines every column.
- Standard errors and intervals sit in figures (error bars; "90% confidence intervals" in the caption note), tables and the supplement, not in sentences.
- Detail goes to footnotes (Looming has 28) and to a long appendix or supplementary material.

## Sentences and words

- Average sentence about 20 to 30 words by my count; paragraphs 60 to 140 words. The shortest paragraphs are in the position paper (about 60 words, about 22 words per sentence).
- Plain verbs: "we find", "we measure", "people dislike bargaining with AI". Concrete examples (a Netflix recommendation, a 50:50 lottery of +$10 and -$12).
- Terms are named in quotes and explained in a clause when they first appear ("loss tolerant: willing to accept negative-expected-value gambles that contain a loss").
- Occasional colour ("a dreamy use case", "golden age"). No hype beyond that.
- A small named frame helps: the markets paper sorts every result into three labelled outcomes (Rational, Human, Erratic) before showing data.

## Headings

- Section titles are short noun phrases that name the topic or the finding: "Widespread loss tolerance in the U.S. population", "Stability of loss aversion", "Single-model LLM market performance".
- Looming puts a two- or three-sentence summary of the result right under each main section heading, before any detail. A reader can follow the paper from headings plus those summaries.
- Order: intro, (background), design/data, results sections, robustness, discussion. Robustness is its own section after the main results.

## Limitations and related work

- The markets paper has a plain section "Potential limitations and broader impacts": three numbered caveats in one paragraph ("First ... Second ... Finally ..."), then why the work still matters, then "a starting point, rather than an endpoint".
- Looming keeps caveats in the discussion, in one paragraph that says which alternative reading remains open. A separate robustness section checks the parametric form, reference points and the standard measures.
- Both end with implications for method (be careful with lab samples; be careful replacing people with off-the-shelf LLMs).

## Figures and tables

- Captions open with the finding as a full sentence ("Contrary to expert predictions, more than half of respondents accept a simple lottery with negative expected value"). A "Notes:" line then gives sample, error bars and sources.
- Tables carry a "Notes:" line that defines each column and metric.
- A figure sits next to the first mention of its result; one figure per main claim.

## What I applied to our paper (issue 144)

1. Each section or subsection heading names its finding, and a short italic summary sits under each Result heading.
2. The first sentence of a paragraph carries the point. One or two rounded numbers per paragraph in the prose (average 7 numbers per prose paragraph before, about 2 now).
3. Exact estimates and ranges live in tables, figure captions and the appendix. Detail tables were moved to the appendix.
4. Each technical term is explained once, in a few words, where it first appears. A glossary is in Appendix A.
5. Short sentences and everyday words. One-sentence "What this means" lines.
6. Related work stays short. Limits are in one paragraph with "First, Second, Third, Finally".
7. Captions start with the finding as a sentence. Tables carry a note that defines each column.
8. Every prompt is shown in the appendix, taken from the code.
