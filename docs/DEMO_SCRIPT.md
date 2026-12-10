# CrisisLens demonstration script

Status: the search walkthrough was rehearsed in the live browser on December 6, 2026. Evaluation references and narration were updated on December 9 after PR #5 merged; the [software tutorial](https://mediaspace.illinois.edu/media/t/1_nkplco8g) has since been published. English narration is paired with English operator notes. The walkthrough covers startup, baseline search, category modes, the no-result case and team contributions.

One presenter may speak for the team. Include a slide showing each member's development contribution in the recording, as required by the instructor clarification in Campuswire #401, “Project Final Code Tutorial.” The separately prepared solo presentation and speaking notes are kept outside this repository.

The [recording checklist](RECORDING_CHECKLIST.md) preserves the preparation steps. The expected outputs below use the December 6, 2026 browser walkthrough with D's `712e33d` API, 76,478 corpus messages and the category predictions from that checkout.

## Scene 1 — purpose and startup

**Operator notes:** Show the README and user guide. Point out the one-time installation and data preparation steps without waiting through a full download. Show the startup commands in two terminals, wait for the API to start, then open `http://127.0.0.1:5500/`. If the services are already running, show the existing terminals instead of starting duplicate processes. The page should show `19 events · 10 categories`.

**Narration:**

> CrisisLens is our CS 410 project for searching historical disaster messages from HumAID. We can choose an event, search with BM25 or TF-IDF, and use predicted information categories to filter or reorder the results.
>
> The user guide links to the initial setup. We use Python 3.12, install the API dependencies, and prepare the corpus. After that, we start the FastAPI service in one terminal and serve the frontend in a second terminal. The frontend does not require a build step. Once both services are ready, we open the local website. The event and category menus come from the running API.

Commands to show, from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Run these in **separate** terminals. Show only the relevant terminal content and the project window.

## Scene 2 — baseline search and method comparison

**Operator notes:** Select the settings below and click **Search messages**. Expand **Scores and message ID** on the first result. Change only Method to TF-IDF and search again. Return to BM25 and search once more before the category examples.

| Setting | Value |
| --- | --- |
| Disaster event | California Wildfires 2018 (`california_wildfires_2018`) |
| Keywords | `death toll and injuries` |
| Method | BM25, then TF-IDF, then BM25 |
| Result limit | 10 |
| Predicted category | All categories |

**Narration:**

> I select California Wildfires 2018 and search for “death toll and injuries.” Each card shows its rank, message text, and predicted category. The details expose the message ID and scores, so we can trace a result through the system.
>
> Now I keep the event and query fixed and change the retrieval method to TF-IDF. This allows us to compare the returned order. Scores from these two methods use different scales, so a larger number across methods does not mean a better result. I switch back to BM25 for the category examples.

**Expected output:** Both baseline searches return 10 results. In this example, both methods rank `tw_1064643660346613762` first. Compare later message IDs or positions; changing methods does not necessarily change the top result. Keyword matching alone does not establish relevance.

## Scene 3 — filter by predicted category

**Operator notes:** Keep the same event, keywords, BM25 and Top 10. Select **Injured or dead people**, choose **Filter · keep this category**, and search. Show the category labels on the first few results.

**Narration:**

> Suppose we want messages about injuries or deaths. Filter keeps only messages predicted in that category. It preserves their baseline retrieval order and applies the result limit after filtering. These labels come from the classifier, so a classification error can hide a relevant message.

**Expected output:** Every result is labeled `Predicted · Injured or dead people`. This example returns 10 results; the first is `tw_1070377277630922752`, originally at baseline rank 3.

## Scene 4 — boost and explain the ranking

**Operator notes:** Change Category mode to **Boost · prioritize this category** and search. Show `Category score × 1.5` in the summary and `Baseline #3 → #1` on the first result, then expand its details. Point out that messages from other categories remain eligible.

**Narration:**

> Boost keeps the other matching categories. The backend multiplies scores for the selected category by 1.5, then sorts the matches again. Here this message moves from baseline rank three to rank one. Its original retrieval score is preserved, while its ranking score includes the boost.
>
> This shows the reranking rule in action. We evaluate relevance separately using the team's judged queries. A message moving upward does not by itself demonstrate better relevance.

Expected first result:

| Field | Expected value |
| --- | --- |
| Message ID | `tw_1070377277630922752` |
| Baseline rank / final rank | 3 / 1 |
| Retrieval score, as displayed | 7.29570 |
| Ranking score, as displayed | 10.9436 |
| Predicted category | Injured or dead people |

The displayed scores use six significant digits. Full API values are recorded in [the integration notes](FRONTEND.md#integration-checks-on-december-6-2026).

This query is Q03 in the completed evaluation. Its nDCG@10 is 0.422 for BM25 and 0.356 for Boost. Keep this as a demonstration of the ranking mechanism; do not present it as an improvement example.

## Scene 5 — no results and recovery

**Operator notes:** Select **All categories**, search for `zzzzqxvnonexistentword98765`, and show **No matching messages**. Restore `death toll and injuries` and search again. Optionally open and close **How to use**.

**Narration:**

> A query with no matching terms produces a clear empty state. It does not mean the server failed. We can broaden the keywords or choose another event. Restoring the original query brings back the results. The help button explains the controls, and the user guide also covers connection errors and restarting the services.

**Expected output:** The empty search shows `0 messages shown` without a connection error. The restored query returns 10 results. There is no need to interrupt the service in this walkthrough.

## Scene 6 — implementation and evidence

**Operator notes:** Show the module documentation links in the README, the classification report and the retrieval report. One presenter can explain the implementation and results in the order below. State the evaluation scope before showing the team contribution slide.

**Narration:**

> The data pipeline produces 76,478 cleaned messages across 19 events with stable message IDs. Retrieval builds an index for each event and implements BM25 and TF-IDF cosine similarity.
>
> The classifier uses TF-IDF features and logistic regression. Its report gives a macro-F1 of 0.7255 on 15,159 held-out messages from the represented events. This does not measure transfer to new events.
>
> The API joins retrieval results with saved category predictions by message ID, applies filtering or boosting, and returns the ranked messages. The frontend loads the available events and categories, submits the selected search settings, and displays the API's order. It also handles empty results, connection errors and overlapping requests.
>
> The completed retrieval comparison uses fifteen queries and 318 judged query-message pairs. Precision at ten counts relevant messages in the top ten, while nDCG also considers their order and relevance grades. BM25 has the highest Precision at ten, at 0.893. Category boost has the highest nDCG at ten, at 0.677, compared with 0.667 for BM25. TF-IDF scores 0.867 and 0.592 on these two metrics.
>
> Boost slightly lowers precision and raises nDCG compared with BM25. Neither difference is statistically significant on this small query set. These results cover BM25, TF-IDF and BM25 boosting at ten results. They do not evaluate category filtering or other result limits.

The figures below are macro-averages over the 15 queries, rounded to three decimals from [metrics.json](../reports/retrieval/metrics.json):

| Method | Precision@10 | nDCG@10 |
| --- | ---: | ---: |
| BM25 | 0.893 | 0.667 |
| TF-IDF cosine | 0.867 | 0.592 |
| Category-aware BM25 (boost ×1.5) | 0.873 | 0.677 |

For Precision@10, grades 1 and 2 count as relevant and the denominator is 10. nDCG uses gain `2^relevance - 1` and an ideal ranking from all judged candidates for each query. The paired randomization p-values for Boost versus BM25 are 0.53125 for Precision@10 and 0.7265625 for nDCG@10. The judged pool covers the fixed runs; unjudged messages and the small query set limit generalization. See the [full report](../reports/retrieval/REPORT.md) for definitions and per-query examples.

Source links for narration: [A: data](DATA_PIPELINE.md), [data counts](../reports/data_stats.md), [B: retrieval](RETRIEVAL.md), [retrieval report](../reports/retrieval/REPORT.md), [C: classifier](CLASSIFICATION.md), [classification report](../reports/classification/REPORT.md), [D: API](API.md), [E: frontend](FRONTEND.md).

## End frame — team contributions

**Operator notes:** Show the team contribution slide and describe each member's completed module using the [README team table](../README.md#team): A — Yeran Zeng (`yeranz2`), B — Peiyang Tian (`tian32`), C — Wenjie Che (`wenjiec4`), D — Ruixuan Zhang (`rz44`) and E — Wei Liu (`weil15`). Include retrieval implementation, the evaluation script and the three-method report under B. Do not invent individual hours or contribution percentages. Point viewers to the README and user guide.

**Narration:**

> To try CrisisLens, follow the setup and user guide linked from the README. They explain how to start both services, run a search, compare methods, and inspect category-aware results.

Use the retrieval figures above. The published video is available at [Illinois Media Space](https://mediaspace.illinois.edu/media/t/1_nkplco8g).
