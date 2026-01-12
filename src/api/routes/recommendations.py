"""
Endpoints de recomendación de películas
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from typing import Optional, List
from src.api.dependencies import get_recommender
from src.api.middleware import limiter
from src.services.recommender import MovieRecommender
from src.models.recommendation import (
    RecommendationRequest,
    RecommendationResponse
)
from fastapi import Request
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

router = APIRouter(prefix="/recommendations")


@router.post("/", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_recommendations(
    request: Request,
    req_body: RecommendationRequest,
):
    """
    Obtiene recomendaciones basadas en una descripción textual
    """
    try:
        # Get specific recommender for the requested strategy
        recommender = get_recommender(req_body.strategy)
        
        results = recommender.recommend(
            req_body.query, 
            req_body.top_k, 
            quality_weight=req_body.quality_weight
        )
        
        return RecommendationResponse(
            query=req_body.query,
            results=results,
            total_found=len(results)
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando recomendaciones: {str(e)}"
        )


@router.get("/by-movie/{movie_index}", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_similar_movies(
    request: Request,
    movie_index: int,
    top_k: int = Query(5, ge=1, le=50, description="Número de recomendaciones"),
    strategy: str = Query("optimized", description="Estrategia de embedding")
):
    """
    Obtiene películas similares a una película específica del catálogo
    """
    # Get specific recommender
    recommender = get_recommender(strategy)
    
    try:
        if movie_index < 0 or movie_index >= len(recommender.df):
            raise HTTPException(
                status_code=404,
                detail=f"Película no encontrada. Índice válido: 0-{len(recommender.df)-1}"
            )
        
        results = recommender.recommend_by_movie_id(movie_index, top_k)
        reference_movie = recommender.df.iloc[movie_index]
        
        return RecommendationResponse(
            query=f"Similar to: {reference_movie['title']} ({reference_movie.get('year', 'N/A')})",
            results=results,
            total_found=len(results)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando recomendaciones: {str(e)}"
        )


@router.get("/search", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def search_movies(
    request: Request,
    q: str = Query(..., min_length=2, description="Descripción de la película"),
    limit: int = Query(5, ge=1, le=50, description="Número de resultados"),
    quality_weight: float = Query(0.0, ge=0.0, le=1.0, description="Peso de calidad (0=Semántico, 1=Popular)"),
    strategy: str = Query("optimized", description="Estrategia de embedding")
):
    """
    Búsqueda de películas por query string (alternativa GET a POST)
    """
    recommender = get_recommender(strategy)
    
    try:
        results = recommender.recommend(q, limit, quality_weight=quality_weight)
        
        return RecommendationResponse(
            query=q,
            results=results,
            total_found=len(results)
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error en búsqueda: {str(e)}"
        )


@router.get("/compare/{movie_a}/{movie_b}")
@limiter.limit("30/minute")
def compare_movies(
    request: Request,
    movie_a: int,
    movie_b: int,
    recommender: MovieRecommender = Depends(get_recommender)
):
    """
    Compara dos películas y calcula su similitud semántica
    
    **Parámetros:**
    - `movie_a`: Índice de la primera película
    - `movie_b`: Índice de la segunda película
    
    **Ejemplo:** `/api/v1/recommendations/compare/100/200`
    
    **Response:**
    ```
    {
        "movie_a": {"title": "Alien", "year": 1979},
        "movie_b": {"title": "The Thing", "year": 1982},
        "similarity_score": 0.7234,
        "interpretation": "Muy similares"
    }
    ```
    """
    try:
        # Validar índices
        if movie_a < 0 or movie_a >= len(recommender.df):
            raise HTTPException(
                status_code=404,
                detail=f"Película A no encontrada. Índice válido: 0-{len(recommender.df)-1}"
            )
        
        if movie_b < 0 or movie_b >= len(recommender.df):
            raise HTTPException(
                status_code=404,
                detail=f"Película B no encontrada. Índice válido: 0-{len(recommender.df)-1}"
            )
        
        # Obtener embeddings de ambas películas
        emb_a = recommender.embeddings[movie_a:movie_a+1]
        emb_b = recommender.embeddings[movie_b:movie_b+1]
        
        # Calcular similitud del coseno
        similarity = float(cosine_similarity(emb_a, emb_b)[0][0])
        
        # Obtener datos de las películas
        movie_a_data = recommender.df.iloc[movie_a]
        movie_b_data = recommender.df.iloc[movie_b]
        
        # Interpretación del score
        if similarity > 0.7:
            interpretation = "Muy similares"
        elif similarity > 0.5:
            interpretation = "Moderadamente similares"
        elif similarity > 0.3:
            interpretation = "Algo similares"
        else:
            interpretation = "Muy diferentes"
        
        return {
            "movie_a": {
                "index": movie_a,
                "title": movie_a_data["title"],
                "year": movie_a_data.get("year"),
                "genres": movie_a_data.get("genres", "Unknown"),
                "plot": movie_a_data.get("plot outline", "")[:150] + "..."
            },
            "movie_b": {
                "index": movie_b,
                "title": movie_b_data["title"],
                "year": movie_b_data.get("year"),
                "genres": movie_b_data.get("genres", "Unknown"),
                "plot": movie_b_data.get("plot outline", "")[:150] + "..."
            },
            "similarity_score": round(similarity, 4),
            "similarity_percentage": round(similarity * 100, 2),
            "interpretation": interpretation
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error comparando películas: {str(e)}"
        )


@router.get("/export")
@limiter.limit("10/minute")
def export_recommendations(
    request: Request,
    q: str = Query(..., min_length=10, description="Query de búsqueda"),
    limit: int = Query(20, ge=1, le=100, description="Número de resultados"),
    format: str = Query("csv", regex="^(csv|json)$", description="Formato: csv o json"),
    recommender: MovieRecommender = Depends(get_recommender)
):
    """
    Exporta resultados de búsqueda en formato CSV o JSON
    
    **Parámetros:**
    - `q`: Query de búsqueda
    - `limit`: Número de películas a exportar (1-100)
    - `format`: Formato de exportación (csv o json)
    
    **Ejemplo CSV:** `/api/v1/recommendations/export?q=space thriller&limit=20&format=csv`
    
    **Ejemplo JSON:** `/api/v1/recommendations/export?q=space thriller&limit=20&format=json`
    
    **Uso:**
    - En navegador: descarga automática
    - En Postman: "Send and Download"
    """
    try:
        # Obtener recomendaciones
        results = recommender.recommend(q, limit)
        
        if not results:
            raise HTTPException(
                status_code=404,
                detail="No se encontraron resultados para esta búsqueda"
            )
        
        # Convertir a DataFrame
        data = [{
            "title": r.title,
            "year": r.year,
            "genres": r.genres,
            "score": round(r.score, 4),
            "plot_outline": r.plot_outline
        } for r in results]
        
        df = pd.DataFrame(data)
        
        # Exportar según formato
        if format == "csv":
            csv_content = df.to_csv(index=False)
            filename = f"recommendations_{q[:30].replace(' ', '_')}.csv"
            
            return Response(
                content=csv_content,
                media_type="text/csv",
                headers={
                    "Content-Disposition": f"attachment; filename={filename}"
                }
            )
        
        else:  # format == "json"
            filename = f"recommendations_{q[:30].replace(' ', '_')}.json"
            
            return Response(
                content=df.to_json(orient="records", indent=2),
                media_type="application/json",
                headers={
                    "Content-Disposition": f"attachment; filename={filename}"
                }
            )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error exportando resultados: {str(e)}"
        )


@router.post("/filtered", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_filtered_recommendations(
    request: Request,
    query: str = Query(..., min_length=10, description="Descripción de la película"),
    top_k: int = Query(5, ge=1, le=50),
    genres: Optional[List[str]] = Query(None, description="Filtrar por géneros (ej: Sci-Fi, Horror)"),
    min_year: Optional[int] = Query(None, ge=1900, le=2030, description="Año mínimo"),
    max_year: Optional[int] = Query(None, ge=1900, le=2030, description="Año máximo"),
    min_score: float = Query(0.0, ge=0.0, le=1.0, description="Score mínimo de similitud"),
    recommender: MovieRecommender = Depends(get_recommender)
):
    """
    Recomendaciones con filtros avanzados por género, año y score
    
    **Ejemplo:** `/api/v1/recommendations/filtered?query=space thriller&genres=Sci-Fi&genres=Horror&min_year=1980&max_year=2000&top_k=10`
    
    **Filtros disponibles:**
    - `genres`: Lista de géneros (se aceptan múltiples)
    - `min_year` / `max_year`: Rango de años
    - `min_score`: Score mínimo de similitud (0-1)
    """
    try:
        # Búsqueda vectorial amplia (5x para tener margen con filtros)
        broad_results = recommender.recommend(query, top_k * 5)
        
        # Aplicar filtros
        filtered = []
        for movie in broad_results:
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
            
            # Parar cuando tengamos suficientes resultados
            if len(filtered) >= top_k:
                break
        
        return RecommendationResponse(
            query=f"{query} (filtrado)",
            results=filtered,
            total_found=len(filtered)
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error aplicando filtros: {str(e)}"
        )

@router.get("/visualize/neighbors/{movie_index}")
def visualize_movie_neighbors(
    movie_index: int,
    n_neighbors: int = Query(20, ge=5, le=100),
    recommender: MovieRecommender = Depends(get_recommender)
):
    """
    Retorna coordenadas 2D de una película y sus vecinos más cercanos
    para visualización en frontend
    
    **Uso:** Dibuja un gráfico de dispersión mostrando similitud espacial
    """
    from sklearn.decomposition import PCA
    
    if movie_index < 0 or movie_index >= len(recommender.df):
        raise HTTPException(status_code=404, detail="Película no encontrada")
    
    # Obtener vecinos
    similar = recommender.recommend_by_movie_id(movie_index, n_neighbors)
    neighbor_indices = [recommender.df[recommender.df['title'] == m.title].index[0] for m in similar]
    
    # Añadir película objetivo
    all_indices = [movie_index] + neighbor_indices
    
    # Reducir a 2D con PCA (rápido)
    embeddings_subset = recommender.embeddings[all_indices]
    pca = PCA(n_components=2)
    coords_2d = pca.fit_transform(embeddings_subset)
    
    # Construir respuesta
    results = []
    for i, idx in enumerate(all_indices):
        movie = recommender.df.iloc[idx]
        results.append({
            "title": movie["title"],
            "year": movie.get("year"),
            "genres": movie.get("genres"),
            "x": float(coords_2d[i, 0]),
            "y": float(coords_2d[i, 1]),
            "is_target": i == 0
        })
    
    return {
        "target_movie": results[0]["title"],
        "n_neighbors": len(results) - 1,
        "movies": results
    }

@router.get("/visualize/neighbors/{movie_index}")
def visualize_movie_neighbors(
    movie_index: int,
    n_neighbors: int = Query(20, ge=5, le=100),
    recommender: MovieRecommender = Depends(get_recommender)
):
    """
    Retorna coordenadas 2D de una película y sus vecinos más cercanos
    para visualización en frontend
    
    **Uso:** Dibuja un gráfico de dispersión mostrando similitud espacial
    """
    from sklearn.decomposition import PCA
    
    if movie_index < 0 or movie_index >= len(recommender.df):
        raise HTTPException(status_code=404, detail="Película no encontrada")
    
    # Obtener vecinos
    similar = recommender.recommend_by_movie_id(movie_index, n_neighbors)
    neighbor_indices = [recommender.df[recommender.df['title'] == m.title].index[0] for m in similar]
    
    # Añadir película objetivo
    all_indices = [movie_index] + neighbor_indices
    
    # Reducir a 2D con PCA (rápido)
    embeddings_subset = recommender.embeddings[all_indices]
    pca = PCA(n_components=2)
    coords_2d = pca.fit_transform(embeddings_subset)
    
    # Construir respuesta
    results = []
    for i, idx in enumerate(all_indices):
        movie = recommender.df.iloc[idx]
        results.append({
            "title": movie["title"],
            "year": movie.get("year"),
            "genres": movie.get("genres"),
            "x": float(coords_2d[i, 0]),
            "y": float(coords_2d[i, 1]),
            "is_target": i == 0
        })
    
    return {
        "target_movie": results[0]["title"],
        "n_neighbors": len(results) - 1,
        "movies": results
    }
