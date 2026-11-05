# Deal or No Deal (Post, van den Assem, Baltussen & Thaler 2008)

## Citation

Post, T., van den Assem, M. J., Baltussen, G., & Thaler, R. H. (2008). Deal or No Deal? Decision Making
under Risk in a Large-Payoff Game Show. *American Economic Review*, 98(1), 38-71. https://doi.org/10.1257/aer.98.1.38

- Data: DataverseNL, https://doi.org/10.34894/TXJK6K (files `20060455_Data.xls`, `20060455_Data_ReadMe.pdf`)
- License: **CC BY 4.0** (per the Dataverse API). Downloaded 2026-11-04.

## What it is

One row per contestant per round. Columns:
- ID, broadcast date, first name, education, gender, age;
- the stop round, the amount won, the round, Deal / No Deal, and the bank offer;
- one 0/1 column per prize: still in play or opened.

| Sheet | Sample | Rows | Contestants |
|---|---|---|---|
| NL1a / NL1b | Dutch TV (top prize 5M euro) | 242 / 23 | 47 / 4 |
| GE1 / GE2 | German TV | 127 / 227 | 20 / 27 |
| US / USX | US TV (regular / deviating prize set) | 355 / 52 | 47 / 6 |
| EXP1 / EXP2 | Classroom experiment, stakes about 40 / 400 euro | 271 / 274 | 40 / 40 |

**Random variation:** which case is opened each round is pure chance. So the change in expected prize from round to round is a natural experiment. The paper's headline: contestants take *more* risk after bad luck and after good luck ("path dependence"). The classroom samples add a stakes manipulation.

## Rules for us

- **Names:** the file has contestants' first names (they appeared on TV). Never write names to outputs or prompts. Use the ID only. The raw files stay out of git (`data/**` is ignored).
- Cite the paper and the Dataverse record. Don't republish the file.
