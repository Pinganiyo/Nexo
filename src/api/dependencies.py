"""
Dependencias compartidas para toda la API
"""
from functools import lru_cache
from src.services.recommender import MovieRecommender
from src.config.settings import (
    MOVIES_PARQUET,
    EMBEDDINGS_FILE,
    FAISS_INDEX_FILE
)
from pathlib import Path


_recommenders = {}

def get_recommender(strategy: str = "optimized") -> MovieRecommender:
    """
    Factory que retorna una instancia de MovieRecommender para la estrategia solicitada.
    Mantiene un caché de instancias para no recargar modelos innecesariamente.
    """
    if strategy not in _recommenders:
        # Validar archivos antes de cargar
        # Note: We rely on MovieRecommender internal logic to fallback or error if files missing
        # but the simplistic check here might need adjustment if we want to be strict.
        # For now, we trust MovieRecommender.__init__ to handle loading.
        
        print(f"[INFO] Loading Recommender for strategy: {strategy}")
        _recommenders[strategy] = MovieRecommender(strategy=strategy)
    
    return _recommenders[strategy]
