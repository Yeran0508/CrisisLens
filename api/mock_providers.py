import re
from collections import Counter
from dataclasses import dataclass
from math import hypot, log, log1p
from typing import Literal


Method = Literal['bm25', 'tfidf']


@dataclass(frozen=True)
class Message:
    message_id: str
    event_id: str
    text: str
    human_category: str


@dataclass(frozen=True)
class SearchHit:
    message_id: str
    text: str
    score: float
    rank: int


# A's mock event catalog and corpus.
EVENTS = {
    'hurricane_harvey': 'Hurricane Harvey',
    'kerala_floods': 'Kerala Floods',
}
CATEGORIES = (
    'urgent_needs',
    'rescue_and_donations',
    'infrastructure_damage',
    'other',
)
MESSAGES = (
    Message('harvey-01', 'hurricane_harvey',
            'Families near the bridge need water and clean water containers.',
            'urgent_needs'),
    Message('harvey-02', 'hurricane_harvey',
            'Volunteers are delivering water and blankets at the shelter.',
            'rescue_and_donations'),
    Message('harvey-03', 'hurricane_harvey',
            'Flooded roads cut access to the hospital and damaged the bridge.',
            'infrastructure_damage'),
    Message('harvey-04', 'hurricane_harvey',
            'The high school shelter opens at six tonight.', 'other'),
    Message('kerala-01', 'kerala_floods',
            'Families on the hill need drinking water and medicine.', 'urgent_needs'),
    Message('kerala-02', 'kerala_floods',
            'Rescue teams are collecting food and water at the camp.',
            'rescue_and_donations'),
    Message('kerala-03', 'kerala_floods',
            'The main road is closed after a bridge collapsed.',
            'infrastructure_damage'),
)


def event_messages(event: str) -> list[Message]:
    return [message for message in MESSAGES if message.event_id == event]


def _token_counts(text: str) -> Counter[str]:
    return Counter(re.findall(r'\w+', text.casefold()))


def _bm25_scores(
    documents: list[Counter[str]], query: Counter[str], frequency: Counter[str]
) -> list[float]:
    k1, b = 1.2, 0.75
    average_length = sum(doc.total() for doc in documents) / len(documents)
    idf = {
        term: log1p((len(documents) - frequency[term] + 0.5) / (frequency[term] + 0.5))
        for term in query
    }
    scores = []
    for doc in documents:
        length_penalty = k1 * (1 - b + b * doc.total() / average_length)
        scores.append(sum(
            weight * doc[term] * (k1 + 1) / (doc[term] + length_penalty)
            for term, weight in idf.items()
        ))
    return scores


def _tfidf_scores(
    documents: list[Counter[str]], query: Counter[str], frequency: Counter[str]
) -> list[float]:
    idf = {
        term: 1 + log((len(documents) + 1) / (count + 1))
        for term, count in frequency.items()
    }
    query_weights = {term: count * idf[term] for term, count in query.items()}
    query_norm = hypot(*query_weights.values())
    scores = []
    for doc in documents:
        weights = {term: count * idf[term] for term, count in doc.items()}
        dot_product = sum(weight * weights.get(term, 0) for term, weight in query_weights.items())
        scores.append(dot_product / (query_norm * hypot(*weights.values())))
    return scores


def search(event: str, query: str, method: Method, top_k: int) -> list[SearchHit]:
    """B's mock search interface over the sample corpus."""
    messages = event_messages(event)
    documents = [_token_counts(message.text) for message in messages]
    frequency = Counter(term for doc in documents for term in doc)
    terms = _token_counts(query)
    query_counts = Counter({term: count for term, count in terms.items() if term in frequency})
    if not query_counts:
        return []

    score_documents = _bm25_scores if method == 'bm25' else _tfidf_scores
    scores = score_documents(documents, query_counts, frequency)
    matches = [(message, score) for message, score in zip(messages, scores) if score > 0]
    matches.sort(key=lambda match: (-match[1], match[0].message_id))
    return [
        SearchHit(message.message_id, message.text, score, rank)
        for rank, (message, score) in enumerate(matches[:top_k], start=1)
    ]


# C's mock predictions use a separate lookup by message ID.
PREDICTIONS = {
    'harvey-01': 'urgent_needs',
    'harvey-02': 'rescue_and_donations',
    'harvey-03': 'infrastructure_damage',
    'harvey-04': 'rescue_and_donations',
    'kerala-01': 'urgent_needs',
    'kerala-02': 'rescue_and_donations',
    'kerala-03': 'infrastructure_damage',
}


def predict_category(message_id: str) -> str:
    return PREDICTIONS[message_id]
