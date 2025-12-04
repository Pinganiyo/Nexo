from pydantic import BaseModel, Field
from typing import List


class RecommendationRequest(BaseModel):
    """Request para recomendaciones"""
    query: str = Field(..., min_length=10, description="Descripción de la película deseada")
    top_k: int = Field(5, ge=1, le=50, description="Número de recomendaciones")


class MovieResult(BaseModel):
    """Resultado individual de recomendación"""
    title: str
    genres: str
    plot_outline: str
    year: float | None
    score: float = Field(..., description="Similarity score (0-1)")


class RecommendationResponse(BaseModel):
    """Respuesta con lista de recomendaciones"""
    query: str
    results: List[MovieResult]
    total_found: int
