import csv
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from scripts.retrieval import Retriever


Method = Literal['bm25', 'tfidf']
CategoryMode = Literal['filter', 'boost']
CATEGORY_BOOST = 1.5
ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / 'data' / 'processed'


@asynccontextmanager
async def lifespan(app: FastAPI):
    corpus = PROCESSED / 'corpus.csv'
    if not corpus.is_file():
        raise RuntimeError('Generate data/processed/corpus.csv with scripts/prepare_data.py before starting the API.')

    retriever = Retriever.from_csv(corpus)
    with (PROCESSED / 'category_predictions.csv').open(encoding='utf-8-sig', newline='') as handle:
        predictions = {row['message_id']: row['predicted_category'] for row in csv.DictReader(handle)}
    labels = ROOT / 'models' / 'classification' / 'labels.json'
    missing = sum(
        row['message_id'] not in predictions
        for index in retriever.indexes.values()
        for row in index.rows
    )
    if missing:
        raise RuntimeError(f'C predictions are missing for {missing} corpus messages. Use matching A and C data.')

    app.state.retriever = retriever
    app.state.predictions = predictions
    app.state.categories = json.loads(labels.read_text(encoding='utf-8'))
    yield


app = FastAPI(title='CrisisLens API', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['GET'])


class Event(BaseModel):
    event_id: str
    name: str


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
    method: Method
    category: str | None
    mode: CategoryMode
    boost_factor: float | None
    results: list[Result]


@app.get('/events')
def list_events(request: Request) -> list[Event]:
    return [
        Event(event_id=event, name=event.replace('_', ' ').title())
        for event in request.app.state.retriever.events
    ]


@app.get('/categories')
def list_categories(request: Request) -> list[str]:
    return request.app.state.categories


@app.get('/search')
def search(
    request: Request,
    event: str,
    query: str,
    method: Method = 'bm25',
    category: str | None = None,
    mode: CategoryMode = 'filter',
    top_k: Annotated[int, Query(ge=1)] = 10,
) -> SearchResponse:
    retriever: Retriever = request.app.state.retriever
    if event not in retriever.indexes:
        raise HTTPException(status_code=404, detail=f'Unknown event: {event}')
    if category is not None and category not in request.app.state.categories:
        raise HTTPException(status_code=404, detail=f'Unknown category: {category}')

    query = query.strip()
    filter_by_category = category is not None and mode == 'filter'
    boost_factor = CATEGORY_BOOST if category is not None and mode == 'boost' else None
    candidate_limit = top_k if category is None else retriever.indexes[event].n
    candidates = retriever.search(event, query, method, candidate_limit)
    predictions = request.app.state.predictions
    ranked = []
    for hit in candidates:
        predicted_category = predictions[hit['message_id']]
        if filter_by_category and predicted_category != category:
            continue
        ranking_score = hit['score']
        if boost_factor is not None and predicted_category == category:
            ranking_score *= boost_factor
        ranked.append((hit, predicted_category, ranking_score))

    if boost_factor is not None:
        ranked.sort(key=lambda entry: (-entry[2], entry[0]['rank']))
    results = [
        Result(
            message_id=hit['message_id'],
            text=hit['text'],
            predicted_category=predicted_category,
            score=hit['score'],
            original_rank=hit['rank'],
            ranking_score=ranking_score,
            rank=rank,
        )
        for rank, (hit, predicted_category, ranking_score) in enumerate(ranked[:top_k], start=1)
    ]
    return SearchResponse(
        event=event,
        query=query,
        method=method,
        category=category,
        mode=mode,
        boost_factor=boost_factor,
        results=results,
    )
