# CrisisLens demonstration script

Status: the search walkthrough was rehearsed in the live browser on December 6, 2026. Evaluation references and narration were updated on December 9 after PR #5 merged; recording and upload are pending. This is a suggested **7–9 minute** walkthrough, not a course-mandated duration. English narration is paired with Chinese operator notes. Adjust timing when rehearsing the spoken narration without omitting startup, baseline search, category modes, the no-result case or team contributions.

One presenter may speak for the team. Include a slide showing each member's development contribution in the recording, as required by the instructor clarification in Campuswire #401, “Project Final Code Tutorial.” The separately prepared solo presentation and speaking notes are kept outside this repository.

Use the [recording checklist](RECORDING_CHECKLIST.md) before recording. The expected outputs below were checked on December 6, 2026 with D's `712e33d` API, 76,478 corpus messages and the branch's category predictions. Recheck the example if the corpus, model, retrieval parameters or API changes.

## Scene 1 — purpose and startup (0:00–1:15)

**操作：** 展示 README 和用户指南。简要指出一次性安装命令与数据准备步骤，不必录完整下载过程。展示两个终端的启动命令，等待 API 启动完成，再打开 `http://127.0.0.1:5500/`。如果服务已在运行，展示已运行的命令即可，勿重复启动占用端口。页面应显示 `19 events · 10 categories`。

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

## Scene 2 — baseline search and method comparison (1:15–2:25)

**操作：** 选择下表设置后点击 **Search messages**。展开第一条结果的 **Scores and message ID**。随后只将 Method 改为 TF-IDF，再搜索；最后切回 BM25 并搜索，为下一段保持一致的基线。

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

**核对：** 两次基线均显示 10 条。当前快照中两种方法的第一条都是 `tw_1064643660346613762`；不应声称更换方法必然改变第一条。对照后续消息的 ID 或顺序说明比较方式即可，不把词法匹配等同于人工相关性判断。

## Scene 3 — filter by predicted category (2:25–3:10)

**操作：** 保持事件、关键词、BM25 和 Top 10。选择 **Injured or dead people**，Category mode 选择 **Filter · keep this category**，然后搜索。展示前几条的类别标签。

**Narration:**

> Suppose we want messages about injuries or deaths. Filter keeps only messages predicted in that category. It preserves their baseline retrieval order and applies the result limit after filtering. These labels come from the classifier, so a classification error can hide a relevant message.

**核对：** 所有返回卡片都应标记 `Predicted · Injured or dead people`。当前示例有 10 条，第一条 ID 是 `tw_1070377277630922752`，基线排名为 3。

## Scene 4 — boost and explain the ranking (3:10–4:10)

**操作：** 将 Category mode 改为 **Boost · prioritize this category** 并搜索。展示摘要中的 `Category score × 1.5`、首条的 `Baseline #3 → #1`，展开其详情。指出仍然保留其他类别的消息。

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

## Scene 5 — no results and recovery (4:10–4:55)

**操作：** 先切回 **All categories**，输入 `zzzzqxvnonexistentword98765` 并搜索，展示 **No matching messages**。恢复 `death toll and injuries`，再搜索。可短暂打开 **How to use**，然后关闭。

**Narration:**

> A query with no matching terms produces a clear empty state. It does not mean the server failed. We can broaden the keywords or choose another event. Restoring the original query brings back the results. The help button explains the controls, and the user guide also covers connection errors and restarting the services.

**核对：** 无结果时显示 `0 messages shown`，没有连接错误提示；恢复后显示 10 条。连接失败与恢复已经单独验证，主视频无需专门中断服务。

## Scene 6 — implementation and evidence (4:55–7:15)

**操作：** 展示 README 的模块文档入口、分类报告和检索评测报告。由同一位讲解者按下面顺序说明实现与结果，无需其他成员提供录音片段。讲清评测范围，再展示团队贡献页。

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

## End frame — team contributions (7:15–8:15)

**操作：** 展示团队贡献页，并由讲解者说明每位成员实际完成的模块。姓名、netID 和分工统一使用 [README 的团队表](../README.md#team)：A — Yeran Zeng（yeranz2），B — Peiyang Tian（tian32），C — Wenjie Che（wenjiec4），D — Ruixuan Zhang（rz44），E — Wei Liu（weil15）。检索部分应包含检索实现、评测脚本和三种方法的对比报告。不要编造个人工时或贡献百分比。口头指出 README 和 User guide，录制后再按清单完成回看、剪辑、上传与链接权限核验。

**Narration:**

> To try CrisisLens, follow the setup and user guide linked from the README. They explain how to start both services, run a search, compare methods, and inspect category-aware results.

Use the verified retrieval figures above. Add a video URL only after recording, upload and viewer-access verification are complete.
