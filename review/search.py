"""Bounded bibliographic search. Raw records stay local. Run from repo root."""
from pathlib import Path
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CACHE = Path(".local/review")
CACHE.mkdir(parents=True, exist_ok=True)
QUERIES = [
    'ti:"multi-agent" AND (ti:"conformity" OR ti:"fault injection" OR ti:"error propagation" OR ti:"anchoring")',
    'ti:"multi-agent debate" AND (abs:"verification" OR abs:"majority voting" OR abs:"conformity")',
    '(ti:"sycophancy" OR ti:"anchoring") AND (abs:"peer" OR abs:"LLM-as-a-judge" OR abs:"multi-agent")',
    '(ti:"verification" OR ti:"verifier") AND (abs:"tool agents" OR abs:"agent trajectories")',
    'ti:"position bias" AND (abs:"multiple choice" OR abs:"LLM-as-a-judge")'
]
SEEDS = "2306.05685 2309.11495 2606.01637 2610.35930 2602.19843 2610.08097 2609.26911 2610.27655 2610.37788 2608.25869 2608.07920 2508.17536 2604.02460".split()

def get(url, name):
    f = CACHE / name
    if not f.exists():
        for attempt in range(3):
            time.sleep(3.2 + attempt * 4)
            try:
                with urllib.request.urlopen(url, timeout=30) as res:
                    raw = res.read()
                if not raw:
                    raise ValueError("Empty result")
                f.write_bytes(raw)
                break
            except OSError:
                if attempt == 2:
                    raise
    return f.read_bytes()

def search():
    records = {}
    for i, query in enumerate(QUERIES + [None]):
        params = {"max_results": 200}
        if query:
            params["search_query"] = f'({query}) AND submittedDate:[202201010000 TO 202612302359]'
        else:
            params["id_list"] = ",".join(SEEDS)
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
        feed = ET.fromstring(get(url, f"q{i}.xml"))
        total = int(feed.findtext("{*}totalResults"))
        entries = feed.findall("{*}entry")
        print(i, total, len(entries), flush=True)
        if len(entries) != total:
            raise ValueError("Incomplete query")
        for e in entries:
            ident = e.findtext("{*}id").split("/")[-1]
            key = ident.split("v")[0]
            record = records.setdefault(key, dict(id=ident, q=[], title=" ".join(
                e.findtext("{*}title").split()), abstract=" ".join(e.findtext("{*}summary").split())))
            record["q"].append(i)
        (CACHE / "results.json").write_text(json.dumps(records, indent=2))

if __name__ == "__main__":
    search()
