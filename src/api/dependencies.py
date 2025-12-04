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


@lru_cache()
def get_recommender() -> MovieRecommender:
    """
    Singleton del MovieRecommender.
    Se carga una sola vez al iniciar la API y se reutiliza.
    """
    # Validar archivos antes de cargar
    required_files = [MOVIES_PARQUET, EMBEDDINGS_FILE, FAISS_INDEX_FILE]
    missing = [f for f in required_files if not Path(f).exists()]
    
    if missing:
        raise RuntimeError(
            f"❌ Archivos faltantes. Ejecuta el pipeline primero:\n"
            f"   {', '.join(map(str, missing))}"
        )
    
    return MovieRecommender()
