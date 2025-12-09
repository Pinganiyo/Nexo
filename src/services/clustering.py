"""
Servicio de clustering para películas usando embeddings
"""
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from sklearn.cluster import KMeans, MiniBatchKMeans
from sklearn.metrics import silhouette_score
import joblib

from src.config.settings import (
    EMBEDDINGS_FILE,
    MOVIES_PARQUET,
    DATA_PROCESSED_PATH,
    get_embedding_file,
    get_cluster_files
)


# Paths para artefactos de clustering (default/full strategy)
CLUSTER_MODEL_FILE = DATA_PROCESSED_PATH / "cluster_model.pkl"
CLUSTER_LABELS_FILE = DATA_PROCESSED_PATH / "cluster_labels.npy"
CLUSTER_CENTROIDS_FILE = DATA_PROCESSED_PATH / "cluster_centroids.npy"
UMAP_COORDS_FILE = DATA_PROCESSED_PATH / "umap_coords.npy"


class MovieClusterer:
    """Motor de clustering para películas basado en embeddings"""
    
    def __init__(self, n_clusters: int = 30, strategy: str = "full"):
        """
        Initialize clusterer with embedding strategy.
        
        Args:
            n_clusters: Number of clusters to create
            strategy: Embedding strategy to use ("full", "genres_only", etc.)
        """
        self.n_clusters = n_clusters
        self.strategy = strategy
        self.model: Optional[KMeans] = None
        self.labels: Optional[np.ndarray] = None
        self.centroids: Optional[np.ndarray] = None
        self.umap_coords: Optional[np.ndarray] = None
        self.df: Optional[pd.DataFrame] = None
        self.embeddings: Optional[np.ndarray] = None
        self._is_fitted = False
        
        # Set file paths based on strategy
        self._set_paths()
    
    def _set_paths(self):
        """Set file paths based on current strategy"""
        cluster_files = get_cluster_files(self.strategy)
        self.labels_file = cluster_files["labels"]
        self.centroids_file = cluster_files["centroids"]
        self.umap_file = cluster_files["umap"]
        self.embeddings_file = get_embedding_file(self.strategy)
        
        # Model file is strategy-specific
        if self.strategy == "full":
            self.model_file = CLUSTER_MODEL_FILE
        else:
            self.model_file = DATA_PROCESSED_PATH / "embeddings" / f"cluster_model_{self.strategy}.pkl"
    
    def load_data(self):
        """Carga embeddings y datos de películas"""
        print(f"📂 Cargando datos para clustering (estrategia: {self.strategy})...")
        self.df = pd.read_parquet(MOVIES_PARQUET)
        
        # Load embeddings for the selected strategy
        if not self.embeddings_file.exists():
            raise FileNotFoundError(
                f"Embeddings file not found for strategy '{self.strategy}': {self.embeddings_file}\n"
                f"Run: python scripts/09_generate_strategy_embeddings.py --strategy {self.strategy}"
            )
        
        self.embeddings = np.load(self.embeddings_file)
        print(f"   ✅ {len(self.df)} películas cargadas")
        print(f"   ✅ Embeddings shape: {self.embeddings.shape}")
        print(f"   ✅ Estrategia: {self.strategy}")
    
    def fit(self, n_clusters: Optional[int] = None) -> "MovieClusterer":
        """
        Entrena el modelo de clustering
        
        Args:
            n_clusters: Número de clusters (usa el del constructor si None)
        """
        if self.embeddings is None:
            self.load_data()
        
        if n_clusters is not None:
            self.n_clusters = n_clusters
        
        print(f"🔄 Entrenando KMeans con {self.n_clusters} clusters...")
        
        # Usar MiniBatchKMeans para datasets grandes (más rápido)
        if len(self.embeddings) > 10000:
            self.model = MiniBatchKMeans(
                n_clusters=self.n_clusters,
                random_state=42,
                batch_size=1024,
                n_init=3
            )
        else:
            self.model = KMeans(
                n_clusters=self.n_clusters,
                random_state=42,
                n_init=10
            )
        
        self.labels = self.model.fit_predict(self.embeddings)
        self.centroids = self.model.cluster_centers_
        self._is_fitted = True
        
        print(f"✅ Clustering completado")
        return self
    
    def save(self):
        """Guarda modelo y artefactos (strategy-aware)"""
        if not self._is_fitted:
            raise ValueError("Modelo no entrenado. Ejecuta fit() primero.")
        
        print(f"💾 Guardando artefactos de clustering (estrategia: {self.strategy})...")
        
        # Ensure parent directory exists
        self.model_file.parent.mkdir(parents=True, exist_ok=True)
        
        joblib.dump(self.model, self.model_file)
        np.save(self.labels_file, self.labels)
        np.save(self.centroids_file, self.centroids)
        
        if self.umap_coords is not None:
            np.save(self.umap_file, self.umap_coords)
        
        print(f"   ✅ Modelo guardado en: {self.model_file}")
        print(f"   ✅ Labels guardados en: {self.labels_file}")
    
    def load(self) -> bool:
        """
        Carga modelo pre-entrenado y artefactos (strategy-aware)
        
        Returns:
            True si se cargó exitosamente, False si no existe
        """
        if not self.labels_file.exists():
            print(f"⚠️ No hay modelo de clustering guardado para estrategia '{self.strategy}'")
            return False
        
        print(f"📂 Cargando modelo de clustering (estrategia: {self.strategy})...")
        
        if self.df is None:
            self.load_data()
        
        if self.model_file.exists():
            self.model = joblib.load(self.model_file)
        
        self.labels = np.load(self.labels_file)
        
        if self.centroids_file.exists():
            self.centroids = np.load(self.centroids_file)
        
        if self.umap_file.exists():
            self.umap_coords = np.load(self.umap_file)
            print(f"   ✅ Coordenadas UMAP cargadas")
        
        self.n_clusters = len(np.unique(self.labels))
        self._is_fitted = True
        
        print(f"✅ Modelo cargado: {self.n_clusters} clusters")
        return True
    
    def compute_umap_coords(self, n_samples: Optional[int] = None) -> np.ndarray:
        """
        Calcula coordenadas UMAP 2D para visualización
        
        Args:
            n_samples: Si se especifica, usa solo una muestra (más rápido)
        """
        from umap import UMAP
        
        if self.embeddings is None:
            self.load_data()
        
        print("🔄 Calculando coordenadas UMAP (puede tardar 2-3 min)...")
        
        embeddings_to_use = self.embeddings
        if n_samples and n_samples < len(self.embeddings):
            print(f"   Usando muestra de {n_samples} películas")
            embeddings_to_use = self.embeddings[:n_samples]
        
        reducer = UMAP(
            n_components=2,
            n_neighbors=15,
            min_dist=0.1,
            metric='cosine',
            random_state=42,
            n_jobs=-1  # Usar todos los cores
        )
        
        self.umap_coords = reducer.fit_transform(embeddings_to_use)
        print(f"✅ UMAP completado: shape {self.umap_coords.shape}")
        
        return self.umap_coords
    
    def get_cluster_stats(self) -> List[Dict]:
        """
        Obtiene estadísticas de cada cluster
        
        Returns:
            Lista de diccionarios con stats por cluster
        """
        if not self._is_fitted:
            raise ValueError("Modelo no entrenado")
        
        stats = []
        for cluster_id in range(self.n_clusters):
            mask = self.labels == cluster_id
            cluster_df = self.df[mask]
            
            # Contar géneros en el cluster
            all_genres = []
            for genres in cluster_df['genres'].dropna():
                all_genres.extend([g.strip() for g in str(genres).split(',')])
            
            from collections import Counter
            genre_counts = Counter(all_genres)
            top_genres = genre_counts.most_common(5)
            
            # Estadísticas de año
            years = cluster_df['year'].dropna()
            
            stats.append({
                "cluster_id": int(cluster_id),
                "movie_count": int(mask.sum()),
                "top_genres": [{"genre": g, "count": c} for g, c in top_genres],
                "dominant_genre": top_genres[0][0] if top_genres else "Unknown",
                "avg_year": float(years.mean()) if len(years) > 0 else None,
                "year_range": {
                    "min": int(years.min()) if len(years) > 0 else None,
                    "max": int(years.max()) if len(years) > 0 else None
                }
            })
        
        return stats
    
    def get_cluster_movies(
        self, 
        cluster_id: int, 
        limit: int = 20,
        sort_by_centrality: bool = True
    ) -> List[Dict]:
        """
        Obtiene películas de un cluster específico
        
        Args:
            cluster_id: ID del cluster
            limit: Número máximo de películas
            sort_by_centrality: Si True, ordena por cercanía al centroide
        """
        if not self._is_fitted:
            raise ValueError("Modelo no entrenado")
        
        if cluster_id < 0 or cluster_id >= self.n_clusters:
            raise ValueError(f"Cluster ID inválido: {cluster_id}")
        
        mask = self.labels == cluster_id
        indices = np.where(mask)[0]
        
        if sort_by_centrality and self.centroids is not None:
            # Calcular distancia al centroide
            centroid = self.centroids[cluster_id]
            cluster_embeddings = self.embeddings[indices]
            distances = np.linalg.norm(cluster_embeddings - centroid, axis=1)
            sorted_idx = np.argsort(distances)
            indices = indices[sorted_idx]
        
        movies = []
        for idx in indices[:limit]:
            movie = self.df.iloc[idx]
            movie_dict = {
                "index": int(idx),
                "title": movie["title"],
                "year": movie.get("year"),
                "genres": movie.get("genres", "Unknown"),
                "plot_outline": str(movie.get("plot outline", ""))[:200],
                "cluster_id": int(cluster_id)
            }
            
            # Añadir coordenadas UMAP si están disponibles
            if self.umap_coords is not None and idx < len(self.umap_coords):
                movie_dict["x"] = float(self.umap_coords[idx, 0])
                movie_dict["y"] = float(self.umap_coords[idx, 1])
            
            movies.append(movie_dict)
        
        return movies
    
    def get_all_movies_with_clusters(self, limit: Optional[int] = None) -> List[Dict]:
        """
        Obtiene todas las películas con su cluster asignado y coordenadas UMAP
        
        Args:
            limit: Límite de películas (None = todas)
        """
        if not self._is_fitted:
            raise ValueError("Modelo no entrenado")
        
        n = limit if limit else len(self.df)
        movies = []
        
        for idx in range(min(n, len(self.df))):
            movie = self.df.iloc[idx]
            movie_dict = {
                "index": int(idx),
                "title": movie["title"],
                "year": movie.get("year"),
                "genres": movie.get("genres", "Unknown"),
                "cluster_id": int(self.labels[idx])
            }
            
            if self.umap_coords is not None and idx < len(self.umap_coords):
                movie_dict["x"] = float(self.umap_coords[idx, 0])
                movie_dict["y"] = float(self.umap_coords[idx, 1])
            
            movies.append(movie_dict)
        
        return movies
    
    def predict_cluster(self, query_embedding: np.ndarray) -> int:
        """Predice el cluster para un nuevo embedding"""
        if not self._is_fitted or self.model is None:
            raise ValueError("Modelo no entrenado")
        
        return int(self.model.predict(query_embedding.reshape(1, -1))[0])
    
    def compute_silhouette_score(self, sample_size: int = 5000) -> float:
        """
        Calcula el silhouette score para evaluar calidad del clustering
        
        Args:
            sample_size: Tamaño de muestra para cálculo (más rápido)
        """
        if not self._is_fitted:
            raise ValueError("Modelo no entrenado")
        
        # Usar muestra para cálculo rápido
        if len(self.embeddings) > sample_size:
            indices = np.random.choice(len(self.embeddings), sample_size, replace=False)
            embeddings_sample = self.embeddings[indices]
            labels_sample = self.labels[indices]
        else:
            embeddings_sample = self.embeddings
            labels_sample = self.labels
        
        score = silhouette_score(embeddings_sample, labels_sample)
        return float(score)
    
    def find_optimal_clusters(
        self, 
        k_range: Tuple[int, int] = (10, 50),
        step: int = 5
    ) -> Dict:
        """
        Encuentra el número óptimo de clusters usando silhouette score
        
        Args:
            k_range: Rango de K a probar (min, max)
            step: Paso entre valores de K
        """
        if self.embeddings is None:
            self.load_data()
        
        print(f"🔍 Buscando K óptimo en rango {k_range}...")
        
        results = []
        best_k = k_range[0]
        best_score = -1
        
        # Usar muestra para acelerar
        sample_size = min(5000, len(self.embeddings))
        indices = np.random.choice(len(self.embeddings), sample_size, replace=False)
        embeddings_sample = self.embeddings[indices]
        
        for k in range(k_range[0], k_range[1] + 1, step):
            print(f"   Probando K={k}...", end=" ")
            
            kmeans = MiniBatchKMeans(n_clusters=k, random_state=42, n_init=3)
            labels = kmeans.fit_predict(embeddings_sample)
            score = silhouette_score(embeddings_sample, labels)
            
            results.append({"k": k, "silhouette": score})
            print(f"silhouette={score:.4f}")
            
            if score > best_score:
                best_score = score
                best_k = k
        
        print(f"\n✅ Mejor K: {best_k} (silhouette={best_score:.4f})")
        
        return {
            "best_k": best_k,
            "best_score": best_score,
            "all_results": results
        }


# Singleton para uso global
_clusterer_instance: Optional[MovieClusterer] = None


def get_clusterer() -> MovieClusterer:
    """Obtiene la instancia singleton del clusterer"""
    global _clusterer_instance
    
    if _clusterer_instance is None:
        _clusterer_instance = MovieClusterer()
        # Intentar cargar modelo existente
        if not _clusterer_instance.load():
            print("⚠️ No hay modelo de clustering. Ejecuta scripts/08_generate_clusters.py")
    
    return _clusterer_instance
