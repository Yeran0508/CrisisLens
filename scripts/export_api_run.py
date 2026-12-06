"""Export search API results for the evaluation queries in B's run CSV format."""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from scripts.retrieval import METHODS, RUN_FIELDS


def export_run(
    base_url: str, queries: Path, output: Path, method: str, mode: str, top_k: int
) -> int:
    rows = []
    boost_factor = None
    with queries.open(encoding='utf-8-sig', newline='') as handle:
        for query in csv.DictReader(handle):
            params = {
                'event': query['event_id'],
                'query': query['query'],
                'method': method,
                'top_k': top_k,
            }
            if mode != 'baseline':
                params.update(category=query['category_hint'], mode=mode)

            with urlopen(f"{base_url.rstrip('/')}/search?{urlencode(params)}", timeout=30) as response:
                payload = json.load(response)
            boost_factor = payload['boost_factor']
            rows.extend(
                {
                    'query_id': query['query_id'],
                    'event_id': payload['event'],
                    'method': payload['method'],
                    'rank': hit['rank'],
                    'message_id': hit['message_id'],
                    'score': f"{hit['ranking_score']:.6f}",
                }
                for hit in payload['results']
            )

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=RUN_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    parameters = {'method': method, 'mode': mode, 'top_k': top_k, 'boost_factor': boost_factor}
    output.with_suffix('.json').write_text(json.dumps(parameters, indent=2) + '\n', encoding='utf-8')
    return len(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    parser.add_argument('--queries', type=Path, default=Path('evaluation/queries.csv'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--method', choices=METHODS, default='bm25')
    parser.add_argument('--mode', choices=('baseline', 'filter', 'boost'), default='baseline')
    parser.add_argument('--top-k', type=int, default=10)
    args = parser.parse_args()
    count = export_run(args.base_url, args.queries, args.output, args.method, args.mode, args.top_k)
    print(f'Wrote {count} results to {args.output}')
