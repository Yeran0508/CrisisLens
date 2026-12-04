# CrisisLens FastAPI 样例

在项目根目录运行。样例使用本地合成数据，可以直接用来联调。

```powershell
python -m pip install -r api/requirements.txt
python -m uvicorn api.main:app --reload
```

打开 `http://127.0.0.1:8000/docs`，在 Swagger UI 里试调接口。

| 接口 | 用途 |
| --- | --- |
| `GET /events` | 返回事件 ID 和显示名称 |
| `GET /categories` | 返回可选的预测类别 ID |
| `GET /search` | 搜索指定事件，并按需筛选或重排 |

## 请求参数

| 参数 | 用法 |
| --- | --- |
| `event` | 必填，使用 `/events` 返回的 `event_id` |
| `query` | 必填，关键词，例如 `water` |
| `method` | `bm25`（默认）或 `tfidf`（TF-IDF 余弦相似度） |
| `category` | 可选，使用 `/categories` 返回的类别 ID。省略即按原始检索排名返回 |
| `mode` | `filter`（默认）仅保留预测为所选类别的消息。`boost` 提升该类别的排名。提供 `category` 时生效 |
| `top_k` | 返回条数上限，正整数，默认 `10` |

## 调用样例

```http
GET /search?event=hurricane_harvey&query=water&method=bm25
GET /search?event=hurricane_harvey&query=water&method=tfidf
GET /search?event=hurricane_harvey&query=water&category=rescue_and_donations&mode=filter&top_k=1
GET /search?event=hurricane_harvey&query=water&category=rescue_and_donations&mode=boost&top_k=1
```

最后一个请求会把 `harvey-02` 从第 2 名提升到第 1 名。

```json
{
  "event": "hurricane_harvey",
  "query": "water",
  "method": "bm25",
  "category": "rescue_and_donations",
  "mode": "boost",
  "results": [
    {
      "message_id": "harvey-02",
      "text": "Volunteers are delivering water and blankets at the shelter.",
      "predicted_category": "rescue_and_donations",
      "score": 0.7083998080050296,
      "original_rank": 2,
      "ranking_score": 1.0625997120075443,
      "rank": 1
    }
  ]
}
```

`score` 和 `original_rank` 来自基础检索。重排时将所选类别的 `ranking_score` 乘以 `1.5`，然后按 `ranking_score` 降序排列，同分时维持原始顺序。类别筛选或重排先处理该事件的全部候选，再截取 `top_k`。`rank` 从 `1` 开始，表示结果的最终顺序。

空白查询、无关键词匹配或筛选后无结果都返回 `200` 和 `results: []`。未知事件或类别返回 `404`，不支持的 `method`、`mode` 或非正整数 `top_k` 返回 `422`。

## 替换模拟模块

`mock_providers.py` 中，A 的模拟语料含消息 ID、事件 ID、文本和人工类别。B 的 `search(event, query, method, top_k)` 在当前事件的内存语料上计算基础分数，返回消息 ID、文本、分数和排名。C 的 `predict_category(message_id)` 按消息 ID 从独立的样例映射读取预测。联调时可用实际语料、检索和预测实现替换这三个来源，前端和评测脚本继续使用同一个 `/search` 接口。
