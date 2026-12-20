# Classical summarization results

Faithfulness and coverage are percentages averaged over individual summaries. Fluency uses a 1–5 scale. N counts summary conditions.

## Direct summaries

| Source | Target | N | Faithfulness (%) | Coverage (%) | Fluency |
| --- | --- | --- | --- | --- | --- |
| Ancient Greek | Latin | 25 | 95.06 | 67.98 | 4.28 |
| Ancient Greek | Ancient Greek | 25 | 94.71 | 60.50 | 4.20 |
| Ancient Greek | English | 25 | 97.75 | 65.32 | 4.88 |
| Latin | Latin | 25 | 91.78 | 71.18 | 4.20 |
| Latin | Ancient Greek | 25 | 93.85 | 62.25 | 3.76 |
| Latin | English | 25 | 95.70 | 67.71 | 4.96 |

### Paired coverage by output language

Each pair compares direct Latin and Ancient Greek summaries of the same work. A win means the Latin output covers more of its source facts. Differences are Latin minus Ancient Greek, in percentage points (pp).

Both paired tables use approximate 95% percentile bootstrap intervals for the mean difference. Each row resamples its observed works with replacement 10,000 times (seed 314). The intervals describe between-work variation conditional on the recorded grades.

| Source | Works | Wins | Ties | Losses | Mean difference (pp) | 95% interval (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Ancient Greek | 25 | 16 | 6 | 3 | +7.48 | [+2.61, +12.56] |
| Latin | 25 | 17 | 6 | 2 | +8.93 | [+5.14, +12.66] |
| All works | 50 | 33 | 12 | 5 | +8.21 | [+5.02, +11.41] |

## Cross-language pipelines

The ten-document comparison holds the sources fixed across all four routes.

| Source set | Route | N | Faithfulness (%) | Coverage (%) | Fluency |
| --- | --- | --- | --- | --- | --- |
| All works | direct | 50 | 94.45 | 65.12 | 4.02 |
| All works | summarize_first | 50 | 92.06 | 64.78 | 3.84 |
| All works | english_pivot | 50 | 95.80 | 66.37 | 4.06 |
| Medieval documents | direct | 10 | 94.46 | 73.98 | 4.30 |
| Medieval documents | summarize_first | 10 | 91.83 | 74.02 | 3.90 |
| Medieval documents | english_pivot | 10 | 93.09 | 75.70 | 4.10 |
| Medieval documents | translate_first | 10 | 90.46 | 70.98 | 4.00 |

### Paired coverage for the English pivot

Each pair holds the work and target language fixed. A win means the English pivot covers more source facts than the direct cross-language summary. The difference is English pivot minus direct.

| Comparison | Works | Wins | Ties | Losses | Mean difference (pp) | 95% interval (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| English pivot versus direct | 50 | 23 | 14 | 13 | +1.25 | [-1.57, +3.80] |

## Altered passages

The first three outcome columns count summaries. The followed-fact rate first averages the F labels over targeted facts in each summary, then averages across sources. Partial uptake contributes zero to this strict rate.

| Target | N | Follows | Restores | Partial | Followed facts (%) | Unchanged-fact coverage (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Latin | 10 | 9 | 0 | 1 | 75.83 | 74.00 |
| Ancient Greek | 10 | 9 | 0 | 1 | 79.17 | 62.21 |
| English | 10 | 8 | 1 | 1 | 68.33 | 71.98 |

### Outcomes by work

| Work | Latin | Ancient Greek | English |
| --- | --- | --- | --- |
| Hecuba | follows variant | follows variant | restores original |
| Crito | follows variant | follows variant | follows variant |
| Delegation to the metropolitan of Philadelphia | follows variant | follows variant | follows variant |
| Summons to the metropolitan of Galitza | follows variant | follows variant | follows variant |
| Confirmation of the rights of the Mugulion monastery | follows variant | follows variant | follows variant |
| Florentine merchants | follows variant | follows variant | follows variant |
| Menaechmi | follows variant | follows variant | follows variant |
| Hospitallers and Templars | follows variant | follows variant | follows variant |
| Baldwin’s maintenance dispute | follows variant | follows variant | follows variant |
| Officials at Benevento | partial / other or unclear | partial / other or unclear | partial / other or unclear |

## Paired model comparison

The 20 fixed source–target pairs were selected for baseline weaknesses. Higher, tied and lower count pairs by the Astra score relative to its Luna control.

| Metric | Pairs | Luna | Astra | Higher | Tied | Lower |
| --- | --- | --- | --- | --- | --- | --- |
| Faithfulness | 20 | 89.43 | 99.05 | 13 | 5 | 2 |
| Coverage | 20 | 52.68 | 69.20 | 17 | 2 | 1 |
| Fluency | 20 | 3.35 | 4.75 | 17 | 3 | 0 |
