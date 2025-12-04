import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from typing import List
from src.services.search_logger import log_search

from src.config.settings import (
    MOVIES_PARQUET,
    EMBEDDINGS_FILE,
    FAISS_INDEX_FILE,
    EMBEDDING_MODEL
)
from src.models.recommendation import MovieResult


class MovieRecommender:
    """Motor de recomendaciones vectoriales"""
    
    def __init__(self):
        print("🚀 Inicializando MovieRecommender...")
        
        # Cargar datos
        self.df = pd.read_parquet(MOVIES_PARQUET)
        self.embeddings = np.load(EMBEDDINGS_FILE)
        self.index = faiss.read_index(str(FAISS_INDEX_FILE))
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        
        print(f"✅ Sistema listo con {len(self.df)} películas indexadas")
    
    def recommend(self, query: str, top_k: int = 5) -> List[MovieResult]:
        """
        Retorna las top_k películas más similares al query.
        
        Args:
            query: Descripción de la película deseada
            top_k: Número de recomendaciones
            
        Returns:
            Lista de MovieResult ordenados por score descendente
        """
        # 1. Vectorizar query
        query_embedding = self.model.encode(
            [query], 
            normalize_embeddings=True
        ).astype("float32")
        
        # 2. Búsqueda en índice FAISS
        scores, indices = self.index.search(query_embedding, top_k)
        
        # 3. Construir resultados
        results = []
        for idx, score in zip(indices[0], scores[0]):
            movie = self.df.iloc[idx]
            results.append(MovieResult(
                title=movie["title"],
                genres=movie.get("genres", "Unknown"),
                plot_outline=movie["plot outline"],
                year=movie.get("year"),
                score=float(score)
            ))

        if results:
            log_search(query, len(results), results[0].score)
        
        return results
    
    def recommend_by_movie_id(self, movie_index: int, top_k: int = 5) -> List[MovieResult]:
        """Recomienda películas similares a una película del dataset"""
        if movie_index < 0 or movie_index >= len(self.df):
            raise ValueError(f"Índice fuera de rango: {movie_index}")
        
        # Usar el embedding de la película directamente
        query_embedding = self.embeddings[movie_index:movie_index+1].astype("float32")
        
        # Buscar (excluir la misma película del resultado)
        scores, indices = self.index.search(query_embedding, top_k + 1)
        
        # Filtrar la película original
        results = []
        for idx, score in zip(indices[0], scores[0]):
            if idx != movie_index:
                movie = self.df.iloc[idx]
                results.append(MovieResult(
                    title=movie["title"],
                    genres=movie.get("genres", "Unknown"),
                    plot_outline=movie["plot outline"],
                    year=movie.get("year"),
                    score=float(score)
                ))
                
                if len(results) >= top_k:
                    break
        
        return results

    def recommend_filtered(
        self, 
        query: str, 
        top_k: int = 5,
        genres: List[str] = None,
        min_year: int = None,
        max_year: int = None,
        min_score: float = 0.0
    ):
        """Recomendación con filtros de metadata"""
        # Búsqueda vectorial amplia
        results = self.recommend(query, top_k * 5)
        
        # Aplicar filtros
        filtered = []
        for movie in results:
            # Filtro por género
            if genres:
                movie_genres = movie.genres.lower()
                if not any(g.lower() in movie_genres for g in genres):
                    continue
            
            # Filtro por año
            if min_year and (movie.year is None or movie.year < min_year):
                continue
            if max_year and (movie.year is None or movie.year > max_year):
                continue
            
            # Filtro por score mínimo
            if movie.score < min_score:
                continue
            
            filtered.append(movie)
            if len(filtered) >= top_k:
                break
        
        return filtered
