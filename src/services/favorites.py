import json
from pathlib import Path
from typing import List, Dict

FAVORITES_FILE = Path("data/processed/favorites.json")

def load_favorites() -> Dict[str, List[int]]:
    if FAVORITES_FILE.exists():
        return json.loads(FAVORITES_FILE.read_text())
    return {}

def save_favorite(user_id: str, movie_index: int):
    favs = load_favorites()
    if user_id not in favs:
        favs[user_id] = []
    if movie_index not in favs[user_id]:
        favs[user_id].append(movie_index)
    FAVORITES_FILE.write_text(json.dumps(favs, indent=2))

def get_user_favorites(user_id: str) -> List[int]:
    return load_favorites().get(user_id, [])
