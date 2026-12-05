# HumAID data audit

Source: https://huggingface.co/datasets/QCRI/HumAID-events

Raw rows: **76,484**. Clean rows: **76,478**. Events: **19**.

The original `train`/`dev`/`test` splits are preserved as `train`/`validation`/`test`. Duplicate text is checked globally after whitespace cleanup, HTML entity decoding, Unicode NFKC normalization and case folding. When copies occur, the test copy is retained before validation, then train. Original message text retains its case and punctuation.

### Clean rows by split

| Value | Count |
| --- | ---: |
| `test` | 15,159 |
| `train` | 53,527 |
| `validation` | 7,792 |

### Clean rows by event

| Value | Count |
| --- | ---: |
| `california_wildfires_2018` | 7,376 |
| `canada_wildfires_2016` | 2,242 |
| `cyclone_idai_2019` | 3,933 |
| `ecuador_earthquake_2016` | 1,563 |
| `greece_wildfires_2018` | 1,515 |
| `hurricane_dorian_2019` | 7,613 |
| `hurricane_florence_2018` | 6,264 |
| `hurricane_harvey_2017` | 9,112 |
| `hurricane_irma_2017` | 9,399 |
| `hurricane_maria_2017` | 7,277 |
| `hurricane_matthew_2016` | 1,654 |
| `italy_earthquake_aug_2016` | 1,201 |
| `kaikoura_earthquake_2016` | 2,195 |
| `kerala_floods_2018` | 7,984 |
| `maryland_floods_2018` | 742 |
| `midwestern_us_floods_2019` | 1,880 |
| `pakistan_earthquake_2019` | 1,958 |
| `puebla_mexico_earthquake_2017` | 2,010 |
| `srilanka_floods_2017` | 560 |

### Clean rows by gold label

| Value | Count |
| --- | ---: |
| `caution_and_advice` | 5,394 |
| `displaced_people_and_evacuations` | 3,999 |
| `infrastructure_and_utility_damage` | 8,162 |
| `injured_or_dead_people` | 7,303 |
| `missing_or_found_people` | 358 |
| `not_humanitarian` | 6,296 |
| `other_relevant_information` | 12,144 |
| `requests_or_urgent_needs` | 2,618 |
| `rescue_volunteering_or_donation_effort` | 21,276 |
| `sympathy_and_support` | 8,928 |

### Invalid rows removed

| Value | Count |
| --- | ---: |
| None | 0 |

### Duplicates removed

| Value | Count |
| --- | ---: |
| `duplicate_text` | 6 |

The smallest class is `missing_or_found_people`; use macro-F1 and per-class recall when evaluating classification. Event sizes also vary substantially.
