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


from src.services.resources import resources

class MovieRecommender:
    """Motor de recomendaciones vectoriales"""
    
    def __init__(self, strategy: str = "optimized"):
        """
        Args:
            strategy: 'optimized' (default), 'full', or any other valid strategy name.
        """
        print(f"🚀 Inicializando MovieRecommender (Strategy: {strategy})...")
        
        # Cargar datos compartidos (Singleton)
        self.df = resources.get_movies_df()
        self.model = resources.get_model()
        
        # Load embeddings based on strategy
        # Fallback to 'full' if 'optimized' file doesn't exist yet for existing users
        from src.config.settings import get_embedding_file
        
        emb_file = get_embedding_file(strategy)
        if not emb_file.exists():
            print(f"⚠️ Strategy '{strategy}' not found at {emb_file}, falling back to 'full'")
            strategy = "full"
            emb_file = get_embedding_file(strategy)
            
        # Use mmap_mode='r' for faster loading of large arrays (read-only)
        # However, for FAISS IndexFlatIP.add(), we usually need a contiguous array in RAM.
        # We load normally for now, but avoiding the model/df reload is the big win.
        self.embeddings = np.load(emb_file)
        
        # Load or rebuild index
        # Ideally we should load a matching index, but for simplicity we rely on FlatIP which is fast to rebuild usually
        # or load the specific one if we saved it per strategy
        # self.index = faiss.read_index(str(FAISS_INDEX_FILE)) # Deprecated single-file loading
        
        # Rebuild the index in memory for current strategy
        # Since this is "optimized" or specific strategy, we must ensure the index matches self.embeddings
        print(f"🔄 Indexing {len(self.embeddings)} vectors for strategy '{strategy}'...")
        dimension = self.embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(self.embeddings.astype('float32'))
        
        # Pre-compute quality metrics (Lazy computation if not present)
        if "quality_score" not in self.df.columns:
             self._compute_quality_metrics()

    def _compute_quality_metrics(self):
        """Helper to compute quality scores on the shared dataframe"""
        # This modifies the shared dataframe! which is fine/good for other strategies to reuse.
        print("📊 Calculando métricas de popularidad (Global)...")
        # Clean and normalize ratings (0-1)
        self.df["rating_val"] = pd.to_numeric(self.df["rating"], errors='coerce').fillna(0)
        self.df["rating_norm"] = self.df["rating_val"] / 10.0
        
        # Clean and normalize votes (log scale 0-1)
        votes_clean = self.df["votes"].astype(str).str.replace(',', '', regex=False)
        votes_numeric = pd.to_numeric(votes_clean, errors='coerce').fillna(0)
        
        self.df["votes_log"] = np.log1p(votes_numeric)
        max_log_votes = self.df["votes_log"].max()
        if max_log_votes > 0:
            self.df["votes_norm"] = self.df["votes_log"] / max_log_votes
        else:
            self.df["votes_norm"] = 0
            
        # Combine rating and votes for a single quality score
        self.df["quality_score"] = (0.7 * self.df["rating_norm"]) + (0.3 * self.df["votes_norm"])
        
        print(f"✅ Sistema listo con {len(self.df)} películas indexadas")
    
    def recommend(self, query: str, top_k: int = 5, quality_weight: float = 0.0) -> List[MovieResult]:
        """
        Retorna las top_k películas más similares al query, 
        ajustadas por quality_weight.
        
        Args:
            query: Descripción de la película deseada
            top_k: Número de recomendaciones
            quality_weight: Peso de la popularidad/calidad (0.0 a 1.0).
                            0.0 = Solo similitud semántica (default)
                            0.5 = Balanceado
                            1.0 = Solo popularidad (dentro de los candidatos)
            
        Returns:
            Lista de MovieResult ordenados por score descendente
        """
        # 1. Vectorizar query
        query_embedding = self.model.encode(
            [query], 
            normalize_embeddings=True
        ).astype("float32")
        
        # 2. Búsqueda en índice FAISS
        # Recuperamos más candidatos (top_k * 10) para tener espacio de reranking
        candidate_k = min(top_k * 20, len(self.df))
        scores, indices = self.index.search(query_embedding, candidate_k)
        
        # 3. Re-ranking con Hybrid Score
        candidates = []
        for idx, sim_score in zip(indices[0], scores[0]):
            if idx == -1: continue
            
            movie = self.df.iloc[idx]
            
            # Hybrid Score Formula
            # Final = (Similarity * (1 - w)) + (Quality * w)
            quality_score = movie["quality_score"]
            
            # Normalizamos sim_score que viene de coseno (usualmente 0-1 pero puede variar)
            # Asumimos que normalize_embeddings=True en FAISS index
            
            final_score = (sim_score * (1 - quality_weight)) + (quality_score * quality_weight)
            
            candidates.append({
                "movie": movie,
                "original_idx": idx,
                "sim_score": sim_score,
                "final_score": final_score
            })
            
        # Ordenar por score final
        candidates.sort(key=lambda x: x["final_score"], reverse=True)
        
        # 4. Construir resultados finales
        results = []
        for item in candidates[:top_k]:
            movie = item["movie"]
            # We need the original index. 'movie' is a Series from the dataframe.
            # However, if we grabbed it via iloc[idx], the name of the series IS the index if the index is unique.
            # But wait, earlier we did: movie = self.df.iloc[idx].
            # "idx" IS the integer position, which corresponds to the dataframe index if it's default range index.
            # Let's verify: In this system, we use integer position as ID for the API.
            results.append(MovieResult(
                id=item["original_idx"], # We need to pass the index we found
                title=movie["title"],
                genres=movie.get("genres", "Unknown"),
                plot_outline=movie["plot outline"],
                year=movie.get("year"),
                cover_url=movie.get("full-size cover url") or movie.get("cover url"),
                poster_url=movie.get("cover url"),
                imdb_id=int(movie["imdbID"]) if pd.notna(movie.get("imdbID")) else None,
                kind=movie.get("kind"),
                score=float(item["final_score"])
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
                    id=int(idx),
                    title=movie["title"],
                    genres=movie.get("genres", "Unknown"),
                    plot_outline=movie["plot outline"],
                    year=movie.get("year"),
                    cover_url=movie.get("full-size cover url") or movie.get("cover url"),
                    poster_url=movie.get("cover url"),
                    imdb_id=int(movie["imdbID"]) if pd.notna(movie.get("imdbID")) else None,
                    kind=movie.get("kind"),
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
