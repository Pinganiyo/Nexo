import os
from typing import List, Optional
from supabase import create_client, Client
from src.models.recommendation import MovieResult
from src.services.search_logger import log_search
from sentence_transformers import SentenceTransformer
from src.config.settings import EMBEDDING_MODEL

# Singleton handling
class GlobalResources:
    _instance = None
    def __init__(self):
        self._model = None
        self._supabase = None
        
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = GlobalResources()
        return cls._instance
    
    def get_model(self):
        if self._model is None:
            print(f"🤖 Loading Model: {EMBEDDING_MODEL}")
            self._model = SentenceTransformer(EMBEDDING_MODEL)
        return self._model

    def get_supabase(self) -> Client:
        if self._supabase is None:
            url = os.getenv("SUPABASE_URL")
            key = os.getenv("SUPABASE_KEY")
            if not url or not key:
                raise ValueError("Supabase credentials missing in .env")
            self._supabase = create_client(url, key)
        return self._supabase

resources = GlobalResources.get_instance()

class MovieRecommender:
    """Motor de recomendaciones usando Supabase pgvector"""
    
    def __init__(self, strategy: str = "optimized"):
        """
        Strategy arg is kept for compatibility but Supabase handles storage.
        """
        print(f"🚀 Initializing SupabaseRecommender...")
        self.supabase = resources.get_supabase()
        self.model = resources.get_model()
        
        # We no longer load DF or Embeddings into memory!
        # This makes the API startup instant and stateless.
        
    def recommend(self, query: str, top_k: int = 5, quality_weight: float = 0.0) -> List[MovieResult]:
        """
        Generates embedding for query and searches in Supabase.
        """
        # 1. Vectorize query
        query_embedding = self.model.encode(
            [query], 
            normalize_embeddings=True
        )[0].tolist()
        
        # 2. Call RPC 'match_movies'
        # Note: RPC function signature: match_movies(query_embedding, match_threshold, match_count)
        # We request more candidates to do post-filtering if needed, but for now we trust the DB to sort by similarity.
        # If quality_weight > 0, we might want to fetch more and rerank in python, 
        # OR update the SQL function to include quality in the sort order. 
        # For this iteration, we'll keep simple similarity search.
        
        try:
            # If applying quality weight, fetch more candidates to re-rank
            fetch_k = top_k * 5 if quality_weight > 0 else top_k
            
            response = self.supabase.rpc(
                'match_movies',
                {
                    'query_embedding': query_embedding,
                    'match_threshold': 0.1, # Loose threshold
                    'match_count': fetch_k
                }
            ).execute()
            
            matches = response.data
            if not matches:
                return []
                
            # Hydrate with full details to ensure we get full_cover_url AND rating
            ids = [m['id'] for m in matches]
            details_resp = self.supabase.table('movies').select('*').in_('id', ids).execute()
            details_map = {d['id']: d for d in details_resp.data}
            
            results = []
            for m in matches:
                mid = m['id']
                detail = details_map.get(mid)
                if detail:
                    # Similarity from Vector Search (Cosine Similarity)
                    similarity = m.get('similarity', 0.0)
                    
                    # Quality Score (Normalized Rating 0-1)
                    rating = detail.get('rating') or 0.0
                    normalized_rating = float(rating) / 10.0
                    
                    # Hybrid Score Calculation
                    # If quality_weight is 0.35: 65% Similarity + 35% Rating
                    final_score = (similarity * (1 - quality_weight)) + (normalized_rating * quality_weight)
                    
                    # Store scores for debugging/display
                    detail['similarity'] = final_score # Overwrite for sorting consistency downstream
                    detail['original_similarity'] = similarity
                    
                    results.append(self._map_item_to_result(detail))
            
            # Re-sort by the NEW hybrid score
            if quality_weight > 0:
                results.sort(key=lambda x: x.score, reverse=True)
                results = results[:top_k]
                 
            if results:
                log_search(query, len(results), results[0].score)
                
            return results

        except Exception as e:
            print(f"Supabase Error: {e}")
            return []
    
    def recommend_by_movie_id(self, movie_index: int, top_k: int = 5) -> List[MovieResult]:
        """
        Recommends based on an existing movie ID.
        First gets the vector of that movie from DB, then searches.
        """
        try:
            # 1. Get embedding for the movie
            # Note: 'movie_index' here acts as the ID PK in our table
            resp = self.supabase.table('movies').select('embedding, title, year').eq('id', movie_index).execute()
            
            if not resp.data:
                raise ValueError(f"Movie ID {movie_index} not found")
                
            movie_data = resp.data[0]
            embedding_str = movie_data.get('embedding')
            
            # Use that embedding to search
            # We must exclude the movie itself, so we ask for top_k + 1
            rpc_resp = self.supabase.rpc(
                'match_movies',
                {
                    'query_embedding': embedding_str, # Supabase library handles string/list conversion
                    'match_threshold': 0.1,
                    'match_count': top_k + 1
                }
            ).execute()
            
            matches = rpc_resp.data
            if not matches:
                return []

            # Hydrate details
            ids = [m['id'] for m in matches if m['id'] != movie_index]
            details_resp = self.supabase.table('movies').select('*').in_('id', ids).execute()
            details_map = {d['id']: d for d in details_resp.data}
            
            results = []
            for m in matches:
                if m['id'] == movie_index:
                    continue
                
                detail = details_map.get(m['id'])
                if detail:
                    detail['similarity'] = m.get('similarity', 0.0)
                    results.append(self._map_item_to_result(detail))
                    
            return results[:top_k]
            
        except Exception as e:
            print(f"Supabase Error: {e}")
            # Fallback or re-raise
            raise e

    def _map_item_to_result(self, item: dict) -> MovieResult:
        return MovieResult(
            id=item['id'],
            title=item['title'],
            genres=item.get('genres') or "Unknown",
            plot_outline=item.get('plot_outline') or "",
            year=item.get('year'),
            cover_url=item.get('cover_url'),
            full_cover_url=item.get('full_cover_url'),
            poster_url=item.get('cover_url'),
            imdb_id=item.get('imdb_id'),
            kind=item.get('kind'),
            score=float(item.get('similarity', 0.0))
        )

    # Added property to mimic old API for routes that might access df directly (legacy)
    # Ideally should refactor routes to not access df
    @property
    def df(self):
         raise NotImplementedError("Legacy 'df' access is disabled. Use Supabase queries.")
    
    @property
    def embeddings(self):
         raise NotImplementedError("Legacy 'embeddings' access is disabled. Use Supabase queries.")

