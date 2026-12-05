"""Download QCRI's public HumAID event-wise JSON files from Hugging Face."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import argparse
import json
import subprocess
import urllib.parse


REVISION = "2e7ea23332006f075068b90d401b178d847b447a"
API = f"https://huggingface.co/api/datasets/QCRI/HumAID-events/tree/{REVISION}?recursive=true"
BASE = f"https://huggingface.co/datasets/QCRI/HumAID-events/resolve/{REVISION}/"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=Path("data/humaid_events"))
DEST = parser.parse_args().output


def fetch(entry: dict) -> tuple[str, int, int]:
    relative = entry["path"]
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    url = BASE + urllib.parse.quote(relative)
    body = subprocess.run(["curl", "-fsSL", "--max-time", "60", url], check=True, capture_output=True).stdout
    if len(body) != entry["size"]:
        raise RuntimeError(f"Size mismatch for {relative}: {len(body)} != {entry['size']}")
    rows = json.loads(body)
    if not isinstance(rows, list):
        raise RuntimeError(f"Expected a JSON list in {relative}")
    target.write_bytes(body)
    return relative, len(body), len(rows)


entries = json.loads(subprocess.run(["curl", "-fsSL", "--max-time", "30", API], check=True, capture_output=True).stdout)
files = [e for e in entries if e["type"] == "file" and e["path"].endswith(".json")]
with ThreadPoolExecutor(max_workers=6) as pool:
    results = [future.result() for future in as_completed(pool.submit(fetch, e) for e in files)]
print(f"files={len(results)} bytes={sum(x[1] for x in results)} rows={sum(x[2] for x in results)}")
print(f"events={len({x[0].split('/')[0] for x in results})}")
