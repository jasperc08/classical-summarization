# Guide to the final corpus

The file [dataset.json](dataset.json) contains 50 original texts and 348 English key facts, with 4–12 facts per text.

Each language contributes seven tragedies, eight comedies, five philosophical works or books, and five medieval documents. The main experiment includes five Latin papal letters and five Greek acts from the Patriarchate of Constantinople. Each text serves as input for summaries in Latin, Ancient Greek, and English.

## Reading a record

Use `id` to join results across runs. `title`, `source_language`, `genre`, and `previously_run` identify the source and pilot overlap. `condition` identifies the original input condition. `text` is the passage supplied to a summarizer. `citation`, `source_license`, and `source_metadata` document the edition, reuse terms, and source-specific details such as locators, length, or checksums.

`source_metadata.source_sha256` is the SHA-256 digest of the UTF-8 bytes of `text`, including its line breaks. `source_words_whitespace` counts whitespace-separated words in that same passage. For pilot records, `original_source_sha256` identifies the text before review and `reviewed_source_sha256` matches the distributed passage.

The numbered `key_facts` are the approved propositions for checking coverage. `key_fact_review` records final approval. Some records also preserve proposition-level evidence or pilot-specific preprocessing, split, hash, and review fields. Evidence coverage varies, and inherited evidence can retain earlier wording. Use the top-level approved facts for scoring.

Give each key fact 1 point for full coverage, 0.5 for partial coverage, and 0 if the summary omits it or gets it wrong. Divide the total by the number of key facts for that source. Average these per-source fractions when comparing runs. Check additional claims against the original passage for factual accuracy. For example, a Greek *Medea* summary can earn credit for reporting that Medea kills her children even if it omits the final confrontation with Jason.

## Greek tragedy

| Title | ID | Key facts |
|---|---|---:|
| Alcestis | `grc_tlg0006.tlg002` | 8 |
| Medea | `grc_tlg0006.tlg003` | 7 |
| Hippolytus | `grc_tlg0006.tlg005` | 8 |
| Hecuba | `grc_tlg0006.tlg007` | 6 |
| Andromache | `grc_tlg0006.tlg006` | 8 |
| Trojan Women | `grc_tlg0006.tlg011` | 8 |
| Bacchae | `grc_tlg0006.tlg017` | 7 |

## Greek comedy

| Title | ID | Key facts |
|---|---|---:|
| Acharnians | `grc_tlg0019.tlg001` | 5 |
| Knights | `grc_tlg0019.tlg002` | 10 |
| Clouds | `grc_tlg0019.tlg003` | 8 |
| Wasps | `grc_tlg0019.tlg004` | 7 |
| Peace | `grc_tlg0019.tlg005` | 6 |
| Lysistrata | `grc_tlg0019.tlg007` | 6 |
| Frogs | `grc_tlg0019.tlg009` | 6 |
| Wealth | `grc_tlg0019.tlg011` | 8 |

## Greek philosophy

| Title | ID | Key facts |
|---|---|---:|
| Euthyphro | `grc_tlg0059.tlg001` | 10 |
| Apology | `grc_tlg0059.tlg002` | 6 |
| Crito | `grc_tlg0059.tlg003` | 6 |
| Meno | `grc_tlg0059.tlg024` | 7 |
| Nicomachean Ethics, Book I | `grc_tlg0086.tlg010` | 6 |

## Latin tragedy

| Title | ID | Key facts |
|---|---|---:|
| Hercules Furens | `la_phi1017.phi001` | 9 |
| Troades | `la_phi1017.phi002` | 12 |
| Medea | `la_phi1017.phi004` | 6 |
| Phaedra | `la_phi1017.phi005` | 7 |
| Oedipus | `la_phi1017.phi006` | 8 |
| Agamemnon | `la_phi1017.phi007` | 7 |
| Thyestes | `la_phi1017.phi008` | 8 |

## Latin comedy

| Title | ID | Key facts |
|---|---|---:|
| Amphitruo | `la_phi0119.phi001` | 8 |
| Aulularia | `la_phi0119.phi003` | 9 |
| Captivi | `la_phi0119.phi005` | 6 |
| Menaechmi | `la_phi0119.phi010` | 10 |
| Miles Gloriosus | `la_phi0119.phi012` | 7 |
| Mostellaria | `la_phi0119.phi013` | 8 |
| Pseudolus | `la_phi0119.phi016` | 8 |
| Rudens | `la_phi0119.phi017` | 6 |

## Latin philosophy

| Title | ID | Key facts |
|---|---|---:|
| De Amicitia | `la_phi0474.phi052` | 4 |
| De Senectute | `la_phi0474.phi051` | 5 |
| De Brevitate Vitae | `la_de-brevitate` | 6 |
| De Ira, Book I | `la_de-ira` | 5 |
| De Rerum Natura, Book I | `la_phi0550.phi001` | 7 |

## Latin papal letters

| Title | ID | Key facts |
|---|---|---:|
| Crusaders’ misconduct | `lat_auvray_2b_0062` | 5 |
| Florentine merchants | `lat_auvray_2a_0222` | 5 |
| Officials at Benevento | `lat_mgh_1_0172` | 7 |
| Hospitallers and Templars | `lat_mgh_1_0426` | 5 |
| Baldwin’s maintenance dispute | `lat_auvray_1a_0555` | 5 |

## Greek patriarchal acts

| Title | ID | Key facts |
|---|---|---:|
| Synodal ruling on the monasteries of Methymna | `grc_register_methymna` | 7 |
| Patriarchal jurisdiction over the Saviour monastery at Sebreia | `grc_register_sebreia` | 5 |
| Delegation to the metropolitan of Philadelphia | `grc_register_philadelphia` | 6 |
| Summons to the metropolitan of Galitza | `grc_register_galitza` | 5 |
| Confirmation of the rights of the Mugulion monastery | `grc_register_mugulion` | 9 |

## Reuse

See [Data licenses and credits](../DATA_LICENSES.md) for the terms for each collection, edited passage and annotation.
