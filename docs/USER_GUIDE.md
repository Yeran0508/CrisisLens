# CrisisLens user guide

CrisisLens searches historical disaster messages from HumAID. Select an event and keywords, compare BM25 with TF-IDF, and use predicted information categories to filter or reorder the results. Categories are model predictions and can be incorrect.

## Start the application

You need Python 3.12, a browser with JavaScript enabled, and an up-to-date `main` checkout. No frontend package installation is needed. The [setup commands](FRONTEND.md#start-locally) cover cloning the repository, creating a virtual environment, installing API dependencies, and downloading/preparing the corpus. Internet access is needed for those initial downloads.

After setup, run these commands from the repository root in two separate terminals. On Windows:

**Terminal 1 — search API**

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Wait for `Application startup complete`. Startup loads the corpus, builds event indexes, and loads the category predictions.

**Terminal 2 — website**

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

On macOS/Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`. Open [CrisisLens](http://127.0.0.1:5500/) and leave both terminals running. The current data shows **19 events · 10 categories** once connected. Stop each server with Ctrl+C when finished. Opening `frontend/index.html` directly is not supported because the page uses JavaScript modules.

## Run your first search

1. Under **Disaster event**, select **California Wildfires 2018**.
2. Enter `death toll and injuries` in **Keywords**.
3. Set **Method** to **BM25**, **Result limit** to **10**, and **Predicted category** to **All categories**.
4. Click **Search messages**, or press Enter in Keywords.
5. Read the ranked message cards. Expand **Scores and message ID** for details.

On a fresh page, **Try a wildfire search** runs these same settings. Changing the form does not automatically rerun a search. The chips above the results describe the request that produced them; **Settings changed. Search to apply them.** identifies unapplied changes. On a narrow screen the settings stack above the results, and a successful search scrolls down to the results.

## Compare methods and categories

| Control | How to use it | What to expect |
| --- | --- | --- |
| Method | Keep the event and keywords fixed, select BM25 or TF-IDF, and search again. | Both retrieve keyword matches, with potentially different rankings. Their scores use different scales. |
| All categories | Select this option to return to the baseline search. | Category mode is disabled; no category restriction or boost is sent. |
| Filter · keep this category | Select a predicted category, choose Filter, and search again. | Only messages predicted in that category remain, preserving their baseline order. |
| Boost · prioritize this category | Select a predicted category, choose Boost, and search again. | The API multiplies that category's ranking scores by 1.5 and reorders all matching messages before applying the result limit. Other categories can remain. |
| Result limit | Choose 10, 20 or 50 and search again. | At most that many messages are shown; fewer can be returned. |

For the first-search example, choose **Injured or dead people** and compare Filter with Boost. Under BM25 Boost, message `tw_1070377277630922752` moves from baseline rank 3 to final rank 1 in the verified corpus snapshot. This illustrates how the rule changes order; it is not evidence that overall relevance improved.

The selected category is predicted for each message in advance. It is not a live classifier confidence threshold. Filtering may hide a relevant message if its category was predicted incorrectly.

The completed [retrieval evaluation](../reports/retrieval/REPORT.md) compares BM25, TF-IDF and BM25 category boost at Top-10 on 15 fixed queries. BM25 had the highest Precision@10, while Boost had the highest nDCG@10. The BM25-versus-Boost differences were not statistically significant, so a higher boosted rank should not be treated as proof of better relevance. Filter and result limits of 20 or 50 remain available in the interface but are outside that evaluation's scope.

## Read a result

- **#1, #2, …** is the final position returned by the API.
- **Predicted · …** is the message's model-predicted category.
- **Baseline #3 → #1** shows a changed position during Boost. A different final rank can also result from other messages moving.
- **Retrieval score** is the original BM25 or TF-IDF score. **Ranking score** includes any category boost. Neither is a probability or classifier confidence value.
- **Baseline rank** is the position before category processing. **Final rank** is the position after that processing.
- **Message ID** identifies the same message across the corpus, predictions and search results.

**10 messages shown** counts only this response. The current API does not provide a total-match count or pagination. All results are restricted to the selected historical event; messages may discuss other locations or events within their text.

## Empty results and errors

To see the no-match state, use **All categories** and search for `zzzzqxvnonexistentword98765`. The page shows **No matching messages**. Try broader keywords or another event. If a category is active, **Search all categories** removes it and reruns the query.

| Symptom | Next step |
| --- | --- |
| `Enter keywords to search.` | Enter nonblank keywords. Existing results are not a new search response. |
| `Search is unavailable` when the page opens | Start the API on port 8000, wait for startup, then click **Reload options**. |
| `We could not finish that search` | Check the API terminal and click **Try again** after recovery. Any previous successful results remain explicitly labeled. |
| A request times out | Check whether the API is responding, then retry. The frontend waits up to 20 seconds per request. |
| Backend reports missing corpus | Run the download and preparation commands in [setup](FRONTEND.md#start-locally). |
| Backend reports missing category predictions or mismatched IDs | Use an up-to-date `main` checkout and its matching corpus/prediction files; follow [the API guide](API.md). |
| The frontend opens but cannot reach a backend on a different address | Set `API_BASE_URL` in `frontend/config.js` to the actual API address, then reload the page. |
| Port 5500 is occupied | Use another available frontend port in the `http.server` command and open that address. If the API port changes, also update `frontend/config.js`. |

Use **How to use** in the header for a short reminder. For implementation details see [FRONTEND.md](FRONTEND.md); for the video walkthrough see [DEMO_SCRIPT.md](DEMO_SCRIPT.md). The [software tutorial](https://mediaspace.illinois.edu/media/t/1_nkplco8g) is published on Illinois Media Space.
