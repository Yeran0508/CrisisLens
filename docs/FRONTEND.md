# Search interface (task E)

The buildless HTML, CSS and JavaScript interface in `frontend/` connects to D's real FastAPI service. It loads events and categories from the API and displays the returned messages in their original response order. No Node.js installation or build is needed to run the page.

This page covers implementation and integration. For an end-user walkthrough, see the [user guide](USER_GUIDE.md); for recording, use the [demo script](DEMO_SCRIPT.md) and [checklist](RECORDING_CHECKLIST.md).

## Start locally

Use Python 3.12 and run commands from the repository root. The `main` branch includes the web interface, API, retrieval code, category predictions and completed retrieval evaluation. See [the API guide](API.md) for backend details. Obtain a new checkout with:

```powershell
git clone https://github.com/Yeran0508/CrisisLens.git
cd CrisisLens
python --version
```

For an existing checkout, preserve any uncommitted work before switching to `main` and updating it with `git pull --ff-only`. E's interface was merged in PR #4 and the retrieval evaluation in PR #5. An ordinary clone now includes both.

Create and install into a virtual environment, once:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r api/requirements.txt
```

If `data/processed/corpus.csv` is missing, prepare the actual HumAID data:

```powershell
.\.venv\Scripts\python.exe scripts/download_humaid_events.py
.\.venv\Scripts\python.exe scripts/prepare_data.py --reports data/reports
```

Start D's API in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Open **http://127.0.0.1:5500/**. Keep both terminals running while using the page. Ctrl+C stops each service. On macOS/Linux the equivalent interpreter is `.venv/bin/python`.

The page must be served over HTTP because it uses JavaScript modules. `frontend/config.js` contains the API address and request timeout. Change the address there if the backend runs elsewhere. The page does not need the saved classification model at runtime; D reads the precomputed predictions.

## Use the interface

1. Select an event, enter keywords and choose BM25 or TF-IDF. Click **Search messages** or press Enter in the query field.
2. Choose a predicted category and **Filter** to keep only that category, or **Boost** to prioritize it. Click Search again to apply the new settings.
3. Use **All categories** to restore baseline retrieval. The category-mode selector is disabled in this state.
4. Expand **Scores and message ID** to inspect the original retrieval score, ranking score, baseline rank and stable message ID. Under Boost, changed ranks are also shown beside the category.
5. The count is the number returned by this request, not the total number of matching messages. The API does not expose pagination or a total-hit count.

The header's **How to use** button explains these controls. The initial **Try a wildfire search** action uses the actual `california_wildfires_2018` event and `death toll and injuries` query from D's examples. Selecting `injured_or_dead_people` lets you inspect filter and boost behavior for the same query. The example ranks below correspond to the documented local walkthrough.

## API mapping and state

- `GET /events` supplies `{event_id,name}` objects. `GET /categories` supplies category strings. Display labels replace underscores with spaces; requests retain the original IDs.
- `GET /search` receives `event`, trimmed `query`, `method` and `top_k`. `category` and `mode` are omitted for All categories. `URLSearchParams` encodes keywords.
- The UI renders `rank`, `text`, `predicted_category`, `score`, `original_rank` and `ranking_score`. The response's `boost_factor` describes active boosting. Filtering and scoring stay in D's backend.
- Requests have a 20-second timeout. A new search cancels the previous one and a request sequence guard prevents stale responses from replacing current results.
- Editing the form does not silently change displayed results. Applied settings are shown above the list, and a notice identifies unapplied changes.
- Zero results, loading, invalid input and connection failure are different states. On a failed search, an existing successful result set is explicitly labeled as previous results.
- Messages and errors are inserted with DOM `textContent`, never `innerHTML`. The page uses local assets and has no external font, analytics or icon dependencies.

## Verification

Run the API-client contract tests with Node.js (optional for development):

```powershell
node --test frontend/tests/api.test.mjs
```

Browser checks should cover both methods, All categories, Filter, Boost, empty keywords, a no-match query, switching events, the result limit, a stopped API and recovery, keyboard submission and a narrow viewport. Compare the rendered message IDs and ordering to `/search` for identical parameters. Scores from BM25 and TF-IDF should not be compared as probabilities.

### Integration checks on December 6, 2026

The local backend used the unmodified `d-api` implementation at `712e33d`, Python 3.12.14, and the corpus generated by A's script. It loaded 19 events, 76,478 messages and 10 categories.

- All eight API-client tests passed, including omitted category parameters, encoded keywords, error responses, cancellation and timeout handling.
- Browser-rendered IDs and ordering matched direct HTTP responses for BM25 and TF-IDF in baseline, filter and boost modes for `california_wildfires_2018` / `death toll and injuries`.
- With BM25 and `injured_or_dead_people` boosting, `tw_1070377277630922752` moved from baseline rank 3 to final rank 1. Its original score stayed 7.295703425891424, and its ranking score was 10.943555138837135.
- Switching to Hurricane Harvey, requesting 20 results, keyboard submission, empty-query validation, no-match results and the help dialog were checked in the browser.
- Stopping the API produced a connection error, retained and labeled the previous successful results, and disabled search on a fresh page load. Recovery was checked after restarting the same backend.
- Desktop and narrow layouts were inspected with no horizontal document overflow. On narrow screens, a successful search scrolls to the results unless the user has already changed the settings.

These checks verify the interface and its integration. Retrieval quality is measured separately in the completed [Top-10 evaluation](../reports/retrieval/REPORT.md). That comparison covers BM25, TF-IDF and BM25 category boost on 15 queries with 318 judged query–message pairs. It does not evaluate Filter or result limits of 20 or 50.
