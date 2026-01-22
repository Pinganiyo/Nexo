import os
from typing import List, Optional
from supabase import create_client, Client
from src.models.recommendation import MovieResult
from src.services.search_logger import log_search
from sentence_transformers import SentenceTransformer
import numpy as np
import json
from src.config.settings import EMBEDDING_MODEL
from sklearn.cluster import KMeans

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
            print(f"[INFO] Loading Model: {EMBEDDING_MODEL}")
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
        print(f"[INFO] Initializing SupabaseRecommender...")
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

    def recommend_for_user(self, user_id: str, top_k: int = 5) -> List[MovieResult]:
        """
        Generates recommendations based on user's watch history.
        Features:
        1. Recency Weighting: Recent movies have higher influence on the profile.
        2. Clustering: Detects diverse tastes (e.g. User likes Anime AND Horror) and creates multiple centroids.
        """
        try:
            # 1. Fetch History (Increased limit for clustering context)
            # We fetch up to 50 items to detect patterns/clusters effectively
            response = self.supabase.table('watch_history')\
                .select('movie_id, viewed_at')\
                .eq('user_id', user_id)\
                .order('viewed_at', desc=True)\
                .limit(50)\
                .execute()
            
            history = response.data
            
            # Rule: Must have seen 2 or more films
            if not history or len(history) < 2:
                return []
            
            # 2. Fetch Movie Details
            hist_imdb_ids = [h['movie_id'] for h in history if h.get('movie_id')]
            if not hist_imdb_ids:
                return []
                
            movies_resp = self.supabase.table('movies')\
                .select('id, title, embedding, imdb_id')\
                .in_('imdb_id', hist_imdb_ids)\
                .execute()
                
            movies_map = {m['imdb_id']: m for m in movies_resp.data}
            # Fallback for string keys
            for m in movies_resp.data:
                movies_map[str(m['imdb_id'])] = m
            
            # 3. Construct Vectors & Identify Watched IDs
            vectors = []
            valid_history_ids = set()
            
            for item in history:
                mid = item.get('movie_id')
                match = None
                
                # Robust Lookup
                if mid in movies_map: match = movies_map[mid]
                elif str(mid) in movies_map: match = movies_map[str(mid)]
                
                if match and match.get('embedding'):
                    emb = match.get('embedding')
                    parsed_emb = None
                    
                    if isinstance(emb, str):
                        try:
                            parsed_emb = json.loads(emb)
                        except: pass
                    elif isinstance(emb, list):
                        parsed_emb = emb
                        
                    if parsed_emb:
                        vectors.append(parsed_emb)
                        valid_history_ids.add(match['id'])

            if not vectors:
                return []
            
            X = np.array(vectors)
            
            # --- RECENCY WEIGHTING ---
            # Exponential decay: Newer items get significantly more weight.
            # 0.95^i means the 10th item has ~60% weight of the 1st.
            decay_factor = 0.95
            weights = np.array([decay_factor ** i for i in range(len(vectors))])
            
            centroids = []
            
            # --- CLUSTERING LOGIC (Nexo 2.0) ---
            # If we have enough data (>= 5), try to find distinct separate tastes.
            if len(vectors) >= 5:
                try:
                    # Dynamic K: 2 clusters for small history, 3 for rich history
                    n_clusters = 2 if len(vectors) < 20 else 3
                    
                    # We cluster based on visual similarity (Vectors), 
                    # but we calculate the centroid of each cluster using Recency Weights.
                    kmeans = KMeans(n_clusters=n_clusters, n_init=10, random_state=42)
                    labels = kmeans.fit_predict(X) 
                    
                    unique_labels = set(labels)
                    for label in unique_labels:
                        # Get indices for this cluster
                        indices = np.where(labels == label)[0]
                        
                        cluster_X = X[indices]
                        cluster_weights = weights[indices]
                        
                        # Weighted Centroid: (Sum(w * v)) / Sum(w)
                        # This ensures that even within a "Horror" cluster, the NEWEST horror movies pull the centroid.
                        weighted_sum = np.dot(cluster_weights, cluster_X)
                        weight_total = np.sum(cluster_weights)
                        
                        if weight_total > 0:
                            centroid = weighted_sum / weight_total
                            centroids.append(centroid.tolist())
                            
                except Exception as e:
                    print(f"Clustering failed (fallback to single centroid): {e}")
                    # Fallback: Single Weighted Average
                    weighted_sum = np.dot(weights, X)
                    centroid = weighted_sum / np.sum(weights)
                    centroids.append(centroid.tolist())
            else:
                # Small History: Single Weighted Average
                weighted_sum = np.dot(weights, X)
                centroid = weighted_sum / np.sum(weights)
                centroids.append(centroid.tolist())

            # 4. Search for EACH Centroid & Merge
            candidates = {} # id -> {obj: ..., sim: ...}
            
            for centroid_vec in centroids:
                fetch_limit = top_k + 5 # Fetch a bit more per cluster
                rpc_resp = self.supabase.rpc(
                    'match_movies',
                    {
                        'query_embedding': centroid_vec,
                        'match_threshold': 0.1,
                        'match_count': fetch_limit
                    }
                ).execute()
                
                matches = rpc_resp.data
                if matches:
                    for m in matches:
                        mid = m['id']
                        # Exclude already watched
                        if mid not in valid_history_ids:
                            # If movie found by multiple clusters, keep the one with higher similarity (?)
                            # Or just keep first found. Let's keep max sim.
                            sim = m.get('similarity', 0.0)
                            if mid not in candidates or sim > candidates[mid].get('similarity', 0.0):
                                candidates[mid] = m

            if not candidates:
                return []
                
            # 5. Hydrate & Sort Results
            all_ids = list(candidates.keys())
            details_resp = self.supabase.table('movies').select('*').in_('id', all_ids).execute()
            details_map = {d['id']: d for d in details_resp.data}
            
            results = []
            for mid, m_match in candidates.items():
                detail = details_map.get(mid)
                if detail:
                    # Use the similarity from the vector search
                    detail['similarity'] = m_match.get('similarity', 0.0)
                    results.append(self._map_item_to_result(detail))
            
            # Sort by Similarity Descending (Best match to ANY of the user's clusters)
            results.sort(key=lambda x: x.score, reverse=True)
            
            return results[:top_k]
            
        except Exception as e:
            print(f"User Algo Error: {e}")
            return []
            
        except Exception as e:
            print(f"User Algo Error: {e}")
            return []

    def get_discovery_sections(self, user_id: str):
        """
        Returns specialized discovery rows:
        1. "Because you watched [Last Movie]"
        2. "Because you like [Top Genre]"
        """
        try:
            # 1. Fetch History (Last 11 for genre analysis)
            response = self.supabase.table('watch_history')\
                .select('movie_id, viewed_at')\
                .eq('user_id', user_id)\
                .order('viewed_at', desc=True)\
                .limit(11)\
                .execute()
            
            history = response.data
            if not history:
                return {}
                
            # Resolve IMDb IDs to Internal IDs/Genres
            hist_imdb_ids = [h['movie_id'] for h in history if h.get('movie_id')]
            if not hist_imdb_ids:
                return {}
                
            movies_resp = self.supabase.table('movies')\
                .select('id, title, genres, embedding, imdb_id')\
                .in_('imdb_id', hist_imdb_ids)\
                .execute()
                
            movies_map = {} # imdb_id -> movie_obj
            for m in movies_resp.data:
                movies_map[m['imdb_id']] = m
                # Also map string version if needed
                movies_map[str(m['imdb_id'])] = m
            
            # --- SECTION A: Because you watched [Last Movie] ---
            last_watched_rec = None
            last_movie_title = ""
            
            # Find the most recent movie object that we actually have in our DB
            last_movie_obj = None
            for h in history:
                raw_id = h.get('movie_id')
                # normalize lookup (try int then str)
                if raw_id in movies_map:
                    last_movie_obj = movies_map[raw_id]
                elif str(raw_id) in movies_map:
                    last_movie_obj = movies_map[str(raw_id)]
                
                if last_movie_obj:
                    break
            
            if last_movie_obj:
                last_movie_title = last_movie_obj['title']
                # Get recommendations using its internal ID
                # We use the existing logic inside recommend_by_movie_id
                try:
                    last_watched_rec = self.recommend_by_movie_id(last_movie_obj['id'], top_k=10)
                except:
                    pass

            # --- SECTION B: Because you like [Top Genre] ---
            top_genre_rec = None
            top_genre_name = ""
            
            genre_counts = {}
            for h in history:
                mid = h.get('movie_id')
                # lookup
                m_obj = None
                if mid in movies_map: m_obj = movies_map[mid]
                elif str(mid) in movies_map: m_obj = movies_map[str(mid)]
                
                if m_obj and m_obj.get('genres'):
                    g_list = [g.strip() for g in m_obj['genres'].split(',')]
                    for g in g_list:
                        genre_counts[g] = genre_counts.get(g, 0) + 1
            
            if genre_counts:
                # Get top genre
                top_genre_name = max(genre_counts, key=genre_counts.get)
                
                # Fetch movies by this genre (Visual Search via Supabase)
                # We can't use 'recommend' (semantic) easily without a text query, 
                # so we just query the DB for top rated in this genre
                g_resp = self.supabase.table('movies')\
                    .select('*')\
                    .ilike('genres', f'%{top_genre_name}%')\
                    .order('rating', desc=True)\
                    .limit(10)\
                    .execute()
                    
                if g_resp.data:
                   top_genre_rec = [self._map_item_to_result(m) for m in g_resp.data]

            # --- SECTION C: Top Rated (Global) ---
            top_rated_rec = []
            try:
                # Retrieve the top 10 movies by rating (Global Leaderboard)
                tr_resp = self.supabase.table('movies')\
                    .select('*')\
                    .order('rating', desc=True)\
                    .limit(10)\
                    .execute()
                    
                if tr_resp.data:
                    top_rated_rec = [self._map_item_to_result(m) for m in tr_resp.data]
            except Exception as e:
                print(f"Top Rated Error: {e}")

            return {
                "last_watched": {
                    "title": last_movie_title,
                    "results": last_watched_rec or []
                },
                "top_genre": {
                    "genre": top_genre_name,
                    "results": top_genre_rec or []
                },
                "top_rated": {
                    "title": "Critically Acclaimed",
                    "results": top_rated_rec or []
                }
            }

        except Exception as e:
            print(f"Discovery Error: {e}")
            return {}

    def _map_item_to_result(self, item: dict) -> MovieResult:
        score_val = 0.0
        if 'similarity' in item:
            score_val = float(item['similarity'])
        elif 'rating' in item and item['rating']:
             # Fallback if no similarity (e.g. genre search) -> normalize rating 0-1
             try:
                 score_val = float(item['rating']) / 10.0
             except: pass
             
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
            score=score_val
        )

    # Added property to mimic old API for routes that might access df directly (legacy)
    # Ideally should refactor routes to not access df
    @property
    def df(self):
         raise NotImplementedError("Legacy 'df' access is disabled. Use Supabase queries.")
    
    @property
    def embeddings(self):
         raise NotImplementedError("Legacy 'embeddings' access is disabled. Use Supabase queries.")

