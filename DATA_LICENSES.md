# Data licenses and credits

## Project materials

Jasper Chen, *How Output Language Shapes Summaries of Latin and Ancient Greek Texts* (2026). [Project repository](https://github.com/jasperc08/classical-summarization).

- The [MIT License](LICENSE) covers the original Python code in `src/` and `scripts/`.
- Jasper Chen licenses the original README, dataset guide, documentation, fact annotations, selection notes, scores and tables under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Give credit, link to the license and describe your changes. Source excerpts retain their own terms.
- The paper PDF and the author's manuscript in `paper/main.tex` are © 2026 Jasper Chen. All rights reserved. You may cite and link to the paper. Contact the author for uses that require permission.
- The ACL formatting files come from the [ACL style repository](https://github.com/acl-org/acl-style-files). Preserve their notices. The header in [acl_natbib.bst](paper/acl_natbib.bst) gives the LaTeX Project Public License terms for that file.

## Source passages

Each [original record](data/dataset.json) identifies its edition in `citation`, its source in `source_metadata.source_url` and its terms in `source_license`. The project extracted text from digital editions and paired it with English fact inventories. See the [dataset guide](data/DATASET_GUIDE.md) and record metadata for passage boundaries and preprocessing.

| Collection | Originals | Edited variants | Terms for the source material |
| --- | ---: | ---: | --- |
| Perseus Digital Library, [Greek](https://github.com/PerseusDL/canonical-greekLit) and [Latin](https://github.com/PerseusDL/canonical-latinLit) editions | 38 | 3 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), subject to individual edition notices |
| Latin Wikisource contributors, Seneca’s [De brevitate vitae](https://la.wikisource.org/wiki/De_brevitate_vitae) and [De ira I](https://la.wikisource.org/wiki/De_ira/Liber_I) | 2 | 0 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) for contributor text under the [Wikimedia terms](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use#7._Licensing_of_Content). See each page’s history for contributors. |
| Giovanni Puccetti, Laura Righi, Ilaria Sabbatini and Andrea Esuli, [The REVERINO Collection of Regesta](https://doi.org/10.5281/zenodo.14971613) | 5 | 4 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Franz Miklosich and Joseph Müller, [Acta et diplomata Graeca medii aevi, vol. I](https://archive.org/details/actaetdiplomata01miklgoog) (1860) | 5 | 3 | Public-domain edition. Act and page numbers appear in each citation. |

Retain the edition credits, source links, copyright and license notices, and indications of changes. The Perseus repositories also ask anyone modifying their material to offer the changes back to Perseus. The project's modifications are available to Perseus in the linked dataset and edit logs.

## Edited passages and generated texts

The ten [edited passages](data/alterations.json) deliberately change details for the experiment. Match `pair_id` to the original `id`. The fields `changed_fact` and `edit_log` document the changes. Jasper Chen releases the three edited Perseus passages under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and his contributions to the other seven variants under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The underlying public-domain texts remain public domain.

The [model outputs](results/runs.jsonl) include summaries and translations. Use `source_id` to locate the original or edited passage and `parent_run_id` to trace intermediate outputs. Preserve applicable source credits and terms when reusing excerpts or adaptations. To the extent Jasper Chen holds rights in these outputs, he licenses adaptations of ShareAlike sources under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and other outputs under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
