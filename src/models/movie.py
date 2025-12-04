from pydantic import BaseModel, Field
from typing import Optional


class MovieCreate(BaseModel):
    """DTO para validación de películas antes de procesar"""
    title: str = Field(..., min_length=1)
    plot_outline: str = Field(..., min_length=10, alias="plot outline")
    genres: Optional[str] = None
    year: Optional[float] = None
    rating: Optional[float] = None
    imdbID: Optional[int] = None
    
    class Config:
        populate_by_name = True


class Movie(MovieCreate):
    """Modelo completo de película procesada"""
    text_for_embedding: str = Field(..., description="Texto enriquecido para vectorización")
    
    @staticmethod
    def from_raw(data: dict) -> "Movie":
        """Construye Movie desde datos raw validados"""
        genres = data.get("genres", "") or ""
        plot = data.get("plot outline", "") or data.get("plot_outline", "")
        
        return Movie(
            title=data["title"],
            plot_outline=plot,
            genres=genres,
            year=data.get("year"),
            rating=data.get("rating"),
            imdbID=data.get("imdbID"),
            text_for_embedding=f"{genres}. {plot}".strip()
        )
