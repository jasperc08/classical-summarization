# How Output Language Shapes Summaries of Latin and Ancient Greek Texts

[Read the final paper (PDF)](paper/classical-summarization.pdf) · [LaTeX source](paper/main.tex)

[Read the result tables](results/tables.md) · [Browse the corpus guide](data/DATASET_GUIDE.md) · [Downloadable condition-level scores](results/conditions.csv)

The study compares how models preserve facts when the output language, route through translation, source wording, or model changes. The fact inventories make those comparisons inspectable. This was my final project for COMS6975: Natural Language Generation and Summarization taken in the Fall 2026 Semester.

## Reproduce the tables

From the repository root, run the following with Python 3.9 or later. The table builder uses the standard library, works offline, and writes `results/tables.md`.

```sh
python3 scripts/build_tables.py
```

## Experiments

| Study | Design | Completed conditions |
|---|---|---:|
| Direct baseline | 50 original works, each summarized in Latin, Ancient Greek and English by GPT-5.6 Luna | 150 |
| Cross-language pipeline | Direct, summarize in the source language then translate, and summarize in English then translate for all 50 works. Translate the full passage first for the ten medieval documents. | 160 |
| Altered passage | GPT-5.6 Luna summarized each of ten altered passages in three languages. The baseline summary in every selected pair had expressed the distinguishing detail. | 30 |
| Model comparison | GPT-6 Astra on 20 preselected source–target pairs with baseline fluency, coverage or factual weaknesses | 20 |

The final design contains 360 conditions. The 50 direct pipeline controls also appear in the baseline, giving 310 distinct final summaries. Ten additional full-document intermediate translations bring the generated-text count to 320. An earlier broader translation attempt had two incomplete first stages and blocked descendants. Its exploratory conditions fall outside these denominators.

## Data and scoring

The approved source passages and ordered English fact inventories are in `data/dataset.json`. Each record carries its edition citation and source license. Retain the record-level attribution and applicable license when redistributing text. The paired variants in `data/alterations.json` preserve the edition credit, modification history, changed-fact indices and baseline evidence. The model-comparison selection records the baseline IDs and reasons for inclusion.

`results/conditions.csv` joins each study, source, language and route to a final run ID, paired baseline ID where applicable, and grades. `results/runs.jsonl` contains each distinct generated text once. Follow its parent ID to recover an intermediate. It also records the model, source and prompt hashes, output cap, completion status, pilot reuse ID and provider token usage. Count unique run IDs when totaling usage. Reused pilot responses retain their historical usage.

An LLM supplied initial grades. Jasper Chen reviewed all summaries and judgments against the sources, including targeted adjudication of disputed readings. Faithfulness divides supported claim groups by assessable claim groups. Unsupported and contradicted groups enter the denominator. Unclear groups are excluded. Coverage assigns 1, 0.5, or 0 to each approved fact. The `fact_scores` string follows corpus order, with `p` indicating half credit. Fluency ranges from 1 to 5. The tables average per-output scores, so each source has equal weight within each language direction. The GPT-6 Astra pairs were chosen for observed weaknesses in GPT-5.6 Luna outputs and assessed with model identity available.

For translated summaries, the evaluation used the intermediate’s established groupings and checked changes in the final wording against the source. Fifteen Latin-document pipeline finals reuse pilot judgments. For the three Benevento finals, coverage follows the final seven-fact inventory, which separates jurisdiction from privileges and stopping harassment from preserving privileges. Pilot claim groupings contribute to the faithfulness metric.

For altered passages, F, R, O and P indicate following the changed detail, restoring the original, omitting the detail, and partial or unresolved uptake within a targeted fact. Overall outcome records whether the distinctive change is identifiable in the summary. The strict fact-level rate also captures episodes the summary omits. Unchanged-fact coverage uses the remaining fact inventory.

## Preview or rerun inference

From the repository root, preview any study without credentials or network access.

```sh
python3 scripts/run_main.py
python3 scripts/run_pipeline.py
python3 scripts/run_altered.py
python3 scripts/run_astra.py
```

For new generation, provide `OPENAI_API_KEY` through your environment or use the hidden interactive prompt. The provider must grant access to the requested model. Append `--run` to the relevant command. For example, `python3 scripts/run_main.py --run --limit 1` sends at most one new request. Run the baseline first and use the same output directory for subsequent studies to share cached stages. New checkpoints and exports go to `final_runs/`. The offline tables read the distributed scores in `results/`; newly generated text needs its own evaluation.

The four launchers call `src/experiment.py`. Prompt templates and stage dependencies are in `src/streams.py`; JSON, dataset and request helpers are in `src/pilot.py`. Summary prompts request approximately 80 words. Translation prompts request the entire supplied text. Only the intermediate text enters the second-stage prompt. A fresh inference run can produce different text and IDs.

## Reuse and attribution

The Python code in `scripts/` and `src/` uses the [MIT License](LICENSE). Original documentation, annotations and scores are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The paper and its LaTeX manuscript are © 2026 Jasper Chen. All rights reserved.

See [Data licenses and credits](DATA_LICENSES.md) for source editions, edited passages, model outputs and third-party files. Keep the source credits and applicable terms with any extracts you share.
