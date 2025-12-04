import json
from datetime import datetime
from pathlib import Path
from src.config.settings import DATA_PROCESSED_PATH

SEARCH_LOG = DATA_PROCESSED_PATH / "search_history.jsonl"

def log_search(query: str, results_count: int, top_score: float):
    """Guarda búsquedas en formato JSONL para análisis"""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "query": query,
        "results_count": results_count,
        "top_score": top_score
    }
    
    with open(SEARCH_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
