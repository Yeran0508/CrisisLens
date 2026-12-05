# CrisisLens JSON API

## 启动服务

在项目根目录运行。首次使用时，先用 A 的脚本下载并生成语料。`--reports data/reports` 将再生成的数据统计写到本地数据目录。

```powershell
python -m pip install -r api/requirements.txt
python scripts/download_humaid_events.py
python scripts/prepare_data.py --reports data/reports
python -m uvicorn api.main:app --reload
```

已生成 `data/processed/corpus.csv` 时，可直接启动服务。服务启动时用 B 的 `Retriever` 建立事件索引，并加载 C 的 `data/processed/category_predictions.csv` 和 `models/classification/labels.json`。按 `message_id` 查找预测。若语料中的消息缺少预测，启动时会报告数据版本不匹配。

打开 `http://127.0.0.1:8000/docs` 可以交互式试调。

| 接口 | 返回值 |
| --- | --- |
| `GET /events` | 事件列表，每项包含 `event_id` 和 `name` |
| `GET /categories` | C 的预测类别 ID 列表 |
| `GET /search` | 带原文、预测类别、分数和排名的结果列表 |

## 搜索参数

| 参数 | 用法 |
| --- | --- |
| `event` | 必填，使用 `/events` 返回的 `event_id` |
| `query` | 必填，关键词，例如 `death toll and injuries` |
| `method` | `bm25`（默认）或 `tfidf`（TF-IDF 余弦相似度） |
| `category` | 可选，使用 `/categories` 返回的类别 ID。省略时按基础检索的顺序返回 |
| `mode` | `filter`（默认）只显示预测为所选类别的消息。`boost` 提高所选类别消息的分数。提供 `category` 时生效 |
| `top_k` | 返回条数上限，正整数，默认 `10` |

空白查询、无匹配或筛选后无结果都返回 `200` 和空 `results`。未知事件或类别返回 `404`，错误的 `method`、`mode` 或 `top_k` 返回 `422`。

## API 示例

同一个查询可用于比较两种基线和两种类别模式。

```http
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&method=bm25
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&method=tfidf
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&category=injured_or_dead_people&mode=filter
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&category=injured_or_dead_people&mode=boost&top_k=1
```

最后一个请求中，消息 `tw_1070377277630922752` 从第 3 名升到第 1 名。示例中的 `text` 是占位文本。

```json
{
  "event": "california_wildfires_2018",
  "query": "death toll and injuries",
  "method": "bm25",
  "category": "injured_or_dead_people",
  "mode": "boost",
  "boost_factor": 1.5,
  "results": [
    {
      "message_id": "tw_1070377277630922752",
      "text": "Message text from the corpus",
      "predicted_category": "injured_or_dead_people",
      "score": 7.295703425891424,
      "original_rank": 3,
      "ranking_score": 10.943555138837135,
      "rank": 1
    }
  ]
}
```

### 排名规则

`score` 和 `original_rank` 始终保留 B 的分数和排名。类别筛选和重排都先处理事件内所有关键词匹配，再截取 `top_k`。

- 基线和筛选沿用 B 的顺序，`ranking_score` 等于 `score`。
- 重排对所选类别使用 `ranking_score = score × 1.5`，其余消息沿用 `score`。按 `ranking_score` 降序排列，同分时按 `original_rank` 升序。
- `rank` 是最终排名，从 `1` 开始。`boost_factor` 记录生效的倍数，其余请求返回 `null`。

## E 前端联调

事件和类别下拉选项从 `/events` 和 `/categories` 获取。前端可跨源调用 GET 接口。显示结果时按响应顺序使用 `rank`、`text` 和 `predicted_category`。

```javascript
const params = new URLSearchParams({
  event: 'california_wildfires_2018',
  query: 'death toll and injuries',
  method: 'bm25',
  category: 'injured_or_dead_people',
  mode: 'boost',
  top_k: '10',
})
const response = await fetch(`http://127.0.0.1:8000/search?${params}`)
const data = await response.json()
if (!response.ok) throw new Error(JSON.stringify(data.detail))
const { results } = data
```

## B 评测联调

服务启动后，在另一个终端导出 run。脚本用 `evaluation/queries.csv` 调用同一个 `/search` 接口。类别模式使用每行的 `category_hint`。CSV 列与 B 的 run 一致，`rank` 和 `score` 对应 API 的最终 `rank` 和 `ranking_score`。同名 JSON 记录基线方法、模式、Top-K 和重排倍数。

```powershell
python -m scripts.export_api_run --method bm25 --top-k 100 --output data/api_runs/bm25.csv
python -m scripts.export_api_run --method tfidf --top-k 100 --output data/api_runs/tfidf.csv
python -m scripts.export_api_run --method bm25 --mode boost --top-k 10 --output data/api_runs/category.csv
python scripts/build_annotation_pool.py --run bm25=data/api_runs/bm25.csv --run tfidf=data/api_runs/tfidf.csv --run category=data/api_runs/category.csv
```

用 `--mode filter` 可导出严格筛选结果。在当前语料上，前两条命令各生成 1,436 条结果，逐行对照 `evaluation/runs/` 的相应基线，ID、顺序和六位小数分数一致。重排 run 覆盖 15 个查询，可以直接传给现有标注池脚本。计算最终 Precision@K 和 nDCG@K 时使用扩充、复核后的相关性标注。

本地集成检查覆盖两种方法在全部 15 个查询上的筛选和重排、原始分数与排名、空结果、`404`、`422` 和浏览器跨源请求。A、B 的现有测试可用 `python -m unittest discover -s tests` 重跑。
