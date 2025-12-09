"""
Endpoints de clustering de películas
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Optional, List
from pydantic import BaseModel

from src.services.clustering import get_clusterer, MovieClusterer


router = APIRouter(prefix="/clusters", tags=["Clustering"])


# ============== Modelos Pydantic ==============

class ClusterStats(BaseModel):
    """Estadísticas de un cluster"""
    cluster_id: int
    movie_count: int
    dominant_genre: str
    top_genres: List[dict]
    avg_year: Optional[float]
    year_range: dict


class ClusterMovie(BaseModel):
    """Película con info de cluster"""
    index: int
    title: str
    year: Optional[float]
    genres: str
    plot_outline: str
    cluster_id: int
    x: Optional[float] = None
    y: Optional[float] = None


class ClusterListResponse(BaseModel):
    """Respuesta con lista de clusters"""
    n_clusters: int
    clusters: List[ClusterStats]


class ClusterMoviesResponse(BaseModel):
    """Respuesta con películas de un cluster"""
    cluster_id: int
    movie_count: int
    movies: List[ClusterMovie]


class ClusterMapResponse(BaseModel):
    """Respuesta con datos para visualización de mapa"""
    n_movies: int
    has_umap_coords: bool
    movies: List[dict]


# ============== Endpoints ==============

@router.get("/", response_model=ClusterListResponse)
def list_clusters():
    """
    Lista todos los clusters con sus estadísticas
    
    **Retorna:**
    - Número total de clusters
    - Para cada cluster: películas, género dominante, rango de años
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        raise HTTPException(
            status_code=503,
            detail="Modelo de clustering no disponible. Ejecuta scripts/08_generate_clusters.py"
        )
    
    stats = clusterer.get_cluster_stats()
    
    return ClusterListResponse(
        n_clusters=clusterer.n_clusters,
        clusters=[ClusterStats(**s) for s in stats]
    )


@router.get("/stats")
def get_clustering_stats():
    """
    Obtiene estadísticas generales del clustering
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        raise HTTPException(
            status_code=503,
            detail="Modelo de clustering no disponible"
        )
    
    # Calcular silhouette (con caché si es posible)
    try:
        silhouette = clusterer.compute_silhouette_score(sample_size=3000)
    except Exception:
        silhouette = None
    
    # Obtener distribución de tamaños
    cluster_sizes = []
    for i in range(clusterer.n_clusters):
        size = int((clusterer.labels == i).sum())
        cluster_sizes.append({"cluster_id": i, "size": size})
    
    cluster_sizes.sort(key=lambda x: x["size"], reverse=True)
    
    return {
        "n_clusters": clusterer.n_clusters,
        "total_movies": len(clusterer.df),
        "silhouette_score": silhouette,
        "has_umap_coords": clusterer.umap_coords is not None,
        "cluster_sizes": cluster_sizes[:10],  # Top 10
        "avg_cluster_size": len(clusterer.df) / clusterer.n_clusters
    }


@router.get("/{cluster_id}", response_model=ClusterMoviesResponse)
def get_cluster_movies(
    cluster_id: int,
    limit: int = Query(20, ge=1, le=100, description="Número de películas"),
    sort_by_centrality: bool = Query(True, description="Ordenar por cercanía al centroide")
):
    """
    Obtiene las películas de un cluster específico
    
    **Parámetros:**
    - `cluster_id`: ID del cluster (0 a N-1)
    - `limit`: Número máximo de películas
    - `sort_by_centrality`: Si True, muestra primero las más representativas
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        raise HTTPException(
            status_code=503,
            detail="Modelo de clustering no disponible"
        )
    
    if cluster_id < 0 or cluster_id >= clusterer.n_clusters:
        raise HTTPException(
            status_code=404,
            detail=f"Cluster no encontrado. IDs válidos: 0-{clusterer.n_clusters - 1}"
        )
    
    movies = clusterer.get_cluster_movies(
        cluster_id, 
        limit=limit, 
        sort_by_centrality=sort_by_centrality
    )
    
    total_in_cluster = int((clusterer.labels == cluster_id).sum())
    
    return ClusterMoviesResponse(
        cluster_id=cluster_id,
        movie_count=total_in_cluster,
        movies=[ClusterMovie(**m) for m in movies]
    )


@router.get("/map/data")
def get_cluster_map_data(
    limit: int = Query(3000, ge=100, le=10000, description="Número de películas a incluir")
):
    """
    Obtiene datos para visualización del mapa de clusters
    
    **Uso:** Para renderizar un scatter plot 2D con clusters coloreados
    
    **Nota:** Requiere que se hayan pre-computado las coordenadas UMAP
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        raise HTTPException(
            status_code=503,
            detail="Modelo de clustering no disponible"
        )
    
    has_coords = clusterer.umap_coords is not None
    
    movies = clusterer.get_all_movies_with_clusters(limit=limit)
    
    return {
        "n_movies": len(movies),
        "n_clusters": clusterer.n_clusters,
        "has_umap_coords": has_coords,
        "movies": movies
    }


@router.get("/movie/{movie_index}/cluster")
def get_movie_cluster(movie_index: int):
    """
    Obtiene el cluster al que pertenece una película
    
    **Retorna:** ID del cluster y películas similares del mismo cluster
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        raise HTTPException(
            status_code=503,
            detail="Modelo de clustering no disponible"
        )
    
    if movie_index < 0 or movie_index >= len(clusterer.df):
        raise HTTPException(
            status_code=404,
            detail=f"Película no encontrada. Índice válido: 0-{len(clusterer.df) - 1}"
        )
    
    cluster_id = int(clusterer.labels[movie_index])
    movie = clusterer.df.iloc[movie_index]
    
    # Obtener otras películas del mismo cluster
    similar_movies = clusterer.get_cluster_movies(cluster_id, limit=10)
    # Filtrar la película actual
    similar_movies = [m for m in similar_movies if m["index"] != movie_index][:5]
    
    # Stats del cluster
    stats = clusterer.get_cluster_stats()
    cluster_stats = next((s for s in stats if s["cluster_id"] == cluster_id), None)
    
    return {
        "movie": {
            "index": movie_index,
            "title": movie["title"],
            "year": movie.get("year"),
            "genres": movie.get("genres", "Unknown")
        },
        "cluster_id": cluster_id,
        "cluster_stats": cluster_stats,
        "similar_in_cluster": similar_movies
    }


@router.get("/genre/{genre}/distribution")
def get_genre_cluster_distribution(
    genre: str,
    limit: int = Query(10, ge=1, le=50)
):
    """
    Muestra cómo se distribuye un género específico entre los clusters
    
    **Uso:** Para entender la relación entre géneros y clusters
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        raise HTTPException(
            status_code=503,
            detail="Modelo de clustering no disponible"
        )
    
    # Encontrar películas con este género
    genre_lower = genre.lower()
    
    distribution = {}
    for idx, (_, row) in enumerate(clusterer.df.iterrows()):
        genres = str(row.get("genres", "")).lower()
        if genre_lower in genres:
            cluster_id = int(clusterer.labels[idx])
            distribution[cluster_id] = distribution.get(cluster_id, 0) + 1
    
    if not distribution:
        raise HTTPException(
            status_code=404,
            detail=f"Género '{genre}' no encontrado"
        )
    
    # Ordenar por frecuencia
    sorted_dist = sorted(distribution.items(), key=lambda x: x[1], reverse=True)
    
    total = sum(distribution.values())
    
    return {
        "genre": genre,
        "total_movies": total,
        "distribution": [
            {
                "cluster_id": cid,
                "count": count,
                "percentage": round(count / total * 100, 2)
            }
            for cid, count in sorted_dist[:limit]
        ]
    }
