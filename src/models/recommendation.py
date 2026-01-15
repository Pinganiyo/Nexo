from pydantic import BaseModel, Field
from typing import List


class RecommendationRequest(BaseModel):
    """Request para recomendaciones"""
    query: str = Field(..., min_length=3, description="Descripción de la película deseada")
    top_k: int = Field(5, ge=1, le=50, description="Número de recomendaciones")
    quality_weight: float = Field(0.0, ge=0.0, le=1.0, description="Peso de calidad/popularidad (0-1)")
    strategy: str = Field("optimized", description="Estrategia de embedding a usar")


class MovieResult(BaseModel):
    """Resultado individual de recomendación"""
    id: int = Field(..., description="Index in the dataframe")
    title: str
    genres: str
    plot_outline: str
    year: float | None
    cover_url: str | None = None
    poster_url: str | None = None
    full_cover_url: str | None = None
    imdb_id: int | None = None
    kind: str | None = None
    score: float = Field(..., description="Similarity score (0-1)")


class RecommendationResponse(BaseModel):
    """Respuesta con lista de recomendaciones"""
    query: str
    results: List[MovieResult]
    total_found: int
