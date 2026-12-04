from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import mock_providers as providers


CategoryMode = Literal['filter', 'boost']
CATEGORY_BOOST = 1.5

app = FastAPI(title='CrisisLens API')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['GET'])


class Result(BaseModel):
    message_id: str
    text: str
    predicted_category: str
    score: float
    original_rank: int
    ranking_score: float
    rank: int


class SearchResponse(BaseModel):
    event: str
    query: str
    method: providers.Method
    category: str | None
    mode: CategoryMode
    results: list[Result]


@app.get('/events')
def list_events() -> list[dict[str, str]]:
    return [{'event_id': event_id, 'name': name} for event_id, name in providers.EVENTS.items()]


@app.get('/categories')
def list_categories() -> tuple[str, ...]:
    return providers.CATEGORIES


@app.get('/search')
def search(
    event: str,
    query: str,
    method: providers.Method = 'bm25',
    category: str | None = None,
    mode: CategoryMode = 'filter',
    top_k: Annotated[int, Query(ge=1)] = 10,
) -> SearchResponse:
    if event not in providers.EVENTS:
        raise HTTPException(status_code=404, detail=f'Unknown event: {event}')
    if category is not None and category not in providers.CATEGORIES:
        raise HTTPException(status_code=404, detail=f'Unknown category: {category}')

    query = query.strip()
    candidate_limit = top_k if category is None else len(providers.event_messages(event))
    candidates = providers.search(event, query, method, candidate_limit)
    ranked = []
    for hit in candidates:
        predicted_category = providers.predict_category(hit.message_id)
        if category is not None and mode == 'filter' and predicted_category != category:
            continue
        ranking_score = hit.score
        if mode == 'boost' and predicted_category == category:
            ranking_score *= CATEGORY_BOOST
        ranked.append((hit, predicted_category, ranking_score))

    ranked.sort(key=lambda entry: (-entry[2], entry[0].rank))
    results = [
        Result(
            message_id=hit.message_id,
            text=hit.text,
            predicted_category=predicted_category,
            score=hit.score,
            original_rank=hit.rank,
            ranking_score=ranking_score,
            rank=rank,
        )
        for rank, (hit, predicted_category, ranking_score) in enumerate(ranked[:top_k], start=1)
    ]
    return SearchResponse(
        event=event, query=query, method=method, category=category, mode=mode, results=results
    )
