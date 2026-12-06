# HumAID message classification

The selected model scored **0.7255 macro-F1** on 15,159 held-out messages from A's fixed event-wise test partitions. Each of the ten categories contributes equally to macro-F1. The split measures performance on held-out messages from the 19 represented events; transfer to new events was not evaluated.

## Model selection

53,527 training messages supplied the vocabulary (119,808 word unigrams and bigrams), IDF weights, and logistic regression coefficients. On the 7,792 validation messages, macro-F1 was 0.7143 with uniform weights and 0.7211 with balanced class weights. The latter was selected before evaluating the test set. See [parameters and reproduction commands](../../docs/CLASSIFICATION.md).

## Held-out recall

| Gold category | Test examples | Recall |
| --- | ---: | ---: |
| caution_and_advice | 1,070 | 0.692 |
| displaced_people_and_evacuations | 790 | 0.890 |
| infrastructure_and_utility_damage | 1,617 | 0.822 |
| injured_or_dead_people | 1,447 | 0.907 |
| missing_or_found_people | 72 | 0.764 |
| not_humanitarian | 1,245 | 0.597 |
| other_relevant_information | 2,407 | 0.513 |
| requests_or_urgent_needs | 521 | 0.641 |
| rescue_volunteering_or_donation_effort | 4,218 | 0.812 |
| sympathy_and_support | 1,772 | 0.778 |

The [confusion matrix](confusion_matrix.csv) gives counts with gold classes in rows and predictions in columns. The [recall CSV](per_class_recall.csv) and [metrics JSON](metrics.json) retain full precision.

## Error analysis

- The most frequent error was other relevant information classified as non-humanitarian (374 messages). The reverse occurred 266 times. Two test messages illustrate the boundary: `tw_1061160297090568194` asks about recurring Canadian wildfires and was labeled relevant; `tw_1061136055250939904` asks why fires recur in California and was labeled non-humanitarian. The model swapped their categories. Similar question wording can occur on both sides of this distinction.
- For 283 messages, rescue, volunteering or donation effort was predicted as other relevant information. In `tw_1061720839073210368`, a reporter checks homes in the path of a wildfire in her spare time. Recognizing this as volunteering requires interpreting the action in context. In D's strict rescue filter this message would disappear even if B retrieved it.
- Injuries and deaths had the highest recall (90.7%). Missing or found people had 55 correct predictions out of only 72 test cases, so even one additional error would move its recall by about 1.4 percentage points.

## Handoff verification

The prediction CSV contains 76,478 unique message IDs, one for every corpus row. All IDs in the local snapshot of B's BM25 and TF-IDF runs (1,436 rows and 15 queries per method) matched. These checks cover the CSV join. The live API integration belongs to D.
