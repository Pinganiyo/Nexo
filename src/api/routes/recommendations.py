"""
Endpoints de recomendación de películas
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from src.api.dependencies import get_recommender
from src.api.middleware import limiter
from src.services.recommender import MovieRecommender
from src.models.recommendation import (
    RecommendationRequest,
    RecommendationResponse
)
from fastapi import Request

router = APIRouter(prefix="/recommendations")


@router.post("/", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_recommendations(
    request: Request,  # Requerido para rate limiting
    req_body: RecommendationRequest,
    recommender: MovieRecommender = Depends(get_recommender)
):
    """
    Obtiene recomendaciones basadas en una descripción textual
    
    **Ejemplo de request:**
    ```
    {
        "query": "A detective solving a murder mystery in a small town",
        "top_k": 5
    }
    ```
    """
    try:
        results = recommender.recommend(req_body.query, req_body.top_k)
        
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
    top_k: int = Query(5, ge=1, le=50, description="Número de recomendaciones")
):
    """
    Obtiene películas similares a una película específica del catálogo
    
    **Rate Limit:** 30 requests/minuto por IP
    
    **Parámetros:**
    - `movie_index`: Índice de la película en el dataset (0 a N-1)
    - `top_k`: Número de recomendaciones (1-50)
    """
    recommender = get_recommender()
    
    try:
        # Validar índice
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
    q: str = Query(..., min_length=10, description="Descripción de la película"),
    limit: int = Query(5, ge=1, le=50, description="Número de resultados")
):
    """
    Búsqueda de películas por query string (alternativa GET a POST)
    
    **Rate Limit:** 30 requests/minuto por IP
    
    **Ejemplo:** `/api/v1/recommendations/search?q=space alien thriller&limit=5`
    """
    recommender = get_recommender()
    
    try:
        results = recommender.recommend(q, limit)
        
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
