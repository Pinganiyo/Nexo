from collections import Counter
import json
from pathlib import Path

ANALYTICS_FILE = Path("data/processed/search_analytics.jsonl")

def log_search(query: str, results_count: int):
    entry = {"query": query, "count": results_count}
    with open(ANALYTICS_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def get_top_queries(limit: int = 10):
    queries = []
    if ANALYTICS_FILE.exists():
        with open(ANALYTICS_FILE) as f:
            queries = [json.loads(line)["query"] for line in f]
    return Counter(queries).most_common(limit)
