# Recording checklist and material inventory

Preparation updated: December 9, 2026. The web interface, API integration and retrieval evaluation are available on `main`. The browser rehearsal below took place on December 6; the narration now includes the completed evaluation. **No video has been recorded or uploaded.** E's final video delivery remains open until the recording, upload and access checks below are complete.

## Available materials

| Material | Location | Status / use |
| --- | --- | --- |
| Working web interface | [`frontend/`](../frontend/) | Available; serves local HTML/CSS/JavaScript and calls D's API. |
| Startup and implementation notes | [FRONTEND.md](FRONTEND.md) | Available; includes tested API behavior and local startup commands. |
| User tutorial | [USER_GUIDE.md](USER_GUIDE.md) | Prepared; covers startup, controls, result interpretation and recovery. |
| Recording sequence and narration | [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | Prepared; English narration with Chinese operator notes and expected outputs. |
| A's source material | [DATA_PIPELINE.md](DATA_PIPELINE.md), [data statistics](../reports/data_stats.md) | Available in the repository; use these for corpus and split claims. |
| B's source material | [RETRIEVAL.md](RETRIEVAL.md), [retrieval report](../reports/retrieval/REPORT.md), [metrics](../reports/retrieval/metrics.json) | Complete Top-10 comparison of BM25, TF-IDF and category boost over 15 queries and 318 judged pairs. |
| C's source material | [CLASSIFICATION.md](CLASSIFICATION.md), [evaluation report](../reports/classification/REPORT.md) | Available; use held-out results with their stated scope. |
| D's source material | [API.md](API.md) | Available; endpoints, ID join, filtering and the 1.5 boost rule. |
| Team contribution slide and solo speaking notes | Prepared separately, outside this repository | Use the names, netIDs and module assignments in the [team table](../README.md#team). One presenter may cover all modules. The contribution slide must appear in the recording. |
| Raw screen/audio recordings | Not created | Create only when recording starts; keep raw media outside the source checkout. |
| Edited tutorial video | Not created | Pending recording, editing and review. |
| Illinois Media Space URL | Pending recording and upload | Add the real URL to README and this checklist after verifying access. |

## Verified preparation

- [x] Frontend uses D's real API and the real local corpus, with 19 events and 10 predicted categories.
- [x] Browser result IDs and ordering match direct API requests for BM25/TF-IDF with baseline, Filter and Boost.
- [x] The BM25 wildfire example demonstrates baseline rank 3 becoming final rank 1 under Boost.
- [x] Event changes, result limit, keyboard search, no-match results and input validation were checked.
- [x] Connection failure is distinct from no matches; previous results are labeled and recovery was checked.
- [x] Desktop and narrow layouts were inspected; eight API-client tests passed.
- [x] Startup instructions, user guide, narration and material inventory are present.
- [x] The scripted browser sequence was rehearsed on December 6, 2026: both baselines, BM25 Filter/Boost, displayed scores, no-match query, restored results and help. No browser console errors were reported during that rehearsal.

The checks above verify application behavior. Retrieval quality is documented separately in the [completed report](../reports/retrieval/REPORT.md); microphone quality and video access still require recording-stage checks. Detailed integration evidence is in [FRONTEND.md](FRONTEND.md#verification).

The instructor clarification in Campuswire #401, “Project Final Code Tutorial,” allows one presenter and requires a slide explaining the distribution of development effort. Other members' recorded clips are optional.

## Before pressing Record

- [ ] Use an up-to-date `main` checkout containing the interface from PR #4 and the evaluation from PR #5. Preserve any local edits before updating the checkout.
- [ ] Start both services using the user guide, or reuse the already running instances. Confirm the page loads search options.
- [ ] Rehearse [the script](DEMO_SCRIPT.md) once on the exact checkout being recorded. If code or data changed, update the expected IDs, scores and narration to the observed behavior.
- [ ] Show startup commands clearly; downloads and environment installation can be explained without recording the entire wait.
- [ ] Choose a readable browser/window size, test microphone volume, and check that the recording captures the intended window and sound. Choose duration from course instructions if a specific limit is supplied; the script's timing is only a suggestion.
- [ ] Close unrelated windows or notifications and avoid displaying credentials or private account information.
- [ ] Match contribution names and netIDs to the [team table](../README.md#team), rehearse their pronunciation and describe completed outputs. Include B's retrieval evaluation and report; use the same verified figures in the slides and narration.
- [ ] Use BM25 P@10 / nDCG@10 = 0.893 / 0.667, TF-IDF = 0.867 / 0.592, and BM25 Boost = 0.873 / 0.677. Explain that Boost versus BM25 is not statistically significant on either metric.
- [ ] Start from a fresh page, with **California Wildfires 2018**, **BM25**, **All categories**, and **10** results ready for the walkthrough.

**Pause here until recording is requested.** This preparation task stops before creating screen/audio recordings.

## During recording and editing — pending

- [ ] Capture startup, a baseline search, method comparison, Filter, Boost, no results, and successful recovery to the original query.
- [ ] Show the boosted message's ID, original/final ranks, original score and ranking score at a readable size.
- [ ] State that labels are predictions, scores are not confidence values, and the corpus is historical.
- [ ] Include the implementation overview and completed classification/retrieval results with their sources and scope. The retrieval comparison covers Top-10 and Boost, not Filter or other K values.
- [ ] Show the team contribution slide in the recording. One person can explain the whole team's work.
- [ ] Review the full recording for readable text, correct settings, understandable audio, clipped words and accidental unrelated content. Trim waiting time without making separate searches appear simultaneous.
- [ ] Check captions or transcript against technical terms, message IDs and numeric claims.

## Upload and final handoff — pending

- [ ] Upload the reviewed tutorial to Illinois Media Space using the course's required access settings.
- [ ] Test the actual share URL using the intended viewer access. Being able to play it in the uploader's signed-in session is not sufficient proof of viewer access.
- [ ] Add the verified video URL to README and this document through the PR workflow.
- [ ] Have the coordinator verify repository visibility and link access against the course requirements; the repository was private during this preparation.
- [ ] Have the coordinator include the repository and video links in the original TextData proposal with `#report`, as specified in the team's task notes.
- [ ] Keep each member's contribution/time record based on actual work; this checklist does not attest to anyone's hours.

Recording, publishing, changing repository visibility and updating the course submission are separate actions still to be completed. E's code PR has merged. Further repository documentation changes and the eventual verified video link should go through a new PR; the separately prepared slides and solo speaking notes remain outside the repository.
