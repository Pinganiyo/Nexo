import pandas as pd
from typing import List
from src.models.movie import MovieCreate
from src.config.settings import MOVIES_PARQUET

COLUMNS_TO_KEEP = [
    # Core identification
    "title",
    "original title", 
    "year",
    "imdbID",
    "kind",
    
    # Content
    "plot outline",
    "plot",
    "genres",
    
    # People
    "director",
    "writer", 
    "cast",
    
    # Technical
    "runtimes",
    "languages",
    "countries",
    "color info",
    
    # Ratings & popularity
    "rating",
    "votes",
    "certificates",
    
    # Media
    "cover url",
    "full-size cover url",
    
    # Alternative titles
    "akas",
]


def validate_row(row: dict) -> bool:
    """Valida una fila usando Pydantic"""
    try:
        MovieCreate(**row)
        return True
    except:
        return False


def extract_main_cast(cast_str: str, n: int = 5) -> str:
    """Extrae los primeros N actores del cast"""
    if pd.isna(cast_str) or not cast_str:
        return ""
    actors = [a.strip() for a in str(cast_str).split(",")]
    return ", ".join(actors[:n])


def parse_runtime(runtime_str) -> int:
    """Convierte runtime a entero (minutos)"""
    if pd.isna(runtime_str):
        return None
    try:
        # Can be "119" or "119 min" etc
        return int(str(runtime_str).split()[0])
    except:
        return None


# Embedding strategies - define what fields to use for each type
EMBEDDING_STRATEGIES = {
    "full": {
        "name": "Full Context",
        "description": "Complete embedding with all semantic fields",
        "fields": ["title", "director", "main_cast", "genres", "year", "plot outline"],
        "template": "{title}. Directed by {director}. Starring {main_cast}. Genres: {genres}. Year: {year}. {plot outline}"
    },
    "genres_only": {
        "name": "Genres Only",
        "description": "Embedding based purely on genre information",
        "fields": ["genres"],
        "template": "{genres}"
    },
    "plot_only": {
        "name": "Plot Only", 
        "description": "Embedding based purely on plot/story",
        "fields": ["plot outline"],
        "template": "{plot outline}"
    },
    "people": {
        "name": "People (Director + Cast)",
        "description": "Embedding based on director and cast",
        "fields": ["director", "main_cast"],
        "template": "Directed by {director}. Starring {main_cast}."
    },
    "metadata": {
        "name": "Metadata",
        "description": "Title, genres, year - no plot",
        "fields": ["title", "genres", "year"],
        "template": "{title}. Genres: {genres}. Year: {year}."
    },
    "genres_decade": {
        "name": "Genres + Decade",
        "description": "Genre and era clustering",
        "fields": ["genres", "decade"],
        "template": "Genres: {genres}. Decade: {decade}s."
    },
    "director_genres": {
        "name": "Director + Genres",
        "description": "Auteur style clustering",
        "fields": ["director", "genres"],
        "template": "Directed by {director}. Genres: {genres}."
    },
    "optimized": {
        "name": "Content Optimized",
        "description": "Best balance for content similarity (Title + Genres + Plot)",
        "fields": ["title", "genres", "plot outline"],
        "template": "Title: {title}. Genres: {genres}. Story: {plot outline}"
    }
}

import json
from pathlib import Path
from src.config.settings import PROJECT_ROOT

STRATEGIES_FILE = PROJECT_ROOT / "data" / "strategies.json"

def load_custom_strategies():
    """Load custom strategies from JSON file and merge with defaults"""
    if STRATEGIES_FILE.exists():
        try:
            with open(STRATEGIES_FILE, "r") as f:
                custom = json.load(f)
                return {**EMBEDDING_STRATEGIES, **custom}
        except Exception as e:
            print(f"⚠️ Error loading strategies.json: {e}")
    return EMBEDDING_STRATEGIES

def save_custom_strategy(key: str, data: dict):
    """Save a new strategy to the JSON file"""
    # Load existing custom strategies
    custom = {}
    if STRATEGIES_FILE.exists():
        try:
            with open(STRATEGIES_FILE, "r") as f:
                custom = json.load(f)
        except:
            custom = {}
            
    # Update
    custom[key] = data
    
    # Save
    with open(STRATEGIES_FILE, "w") as f:
        json.dump(custom, f, indent=2)
        
    # Update in-memory dict (hacky but works for current process)
    EMBEDDING_STRATEGIES[key] = data
    return True

# Initialize strategies on module load
EMBEDDING_STRATEGIES = load_custom_strategies()


def build_embedding_text(row: pd.Series, strategy: str = "full") -> str:
    """
    Build embedding text based on selected strategy.
    
    Args:
        row: DataFrame row with movie data
        strategy: Key from EMBEDDING_STRATEGIES
    
    Returns:
        Formatted text string for embedding
    """
    if strategy not in EMBEDDING_STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy}. Available: {list(EMBEDDING_STRATEGIES.keys())}")
    
    config = EMBEDDING_STRATEGIES[strategy]
    template = config["template"]
    
    # Build values dict with fallbacks
    values = {
        "title": str(row.get("title", "")) or "Unknown",
        "director": str(row.get("director", "")) if pd.notna(row.get("director")) else "unknown",
        "main_cast": str(row.get("main_cast", "")) if pd.notna(row.get("main_cast")) else "",
        "genres": str(row.get("genres", "")) if pd.notna(row.get("genres")) else "",
        "year": str(int(row.get("year", 0))) if pd.notna(row.get("year")) else "unknown",
        "decade": str(int(row.get("decade", 0))) if pd.notna(row.get("decade")) else "unknown",
        "plot outline": str(row.get("plot outline", "")) if pd.notna(row.get("plot outline")) else "",
    }
    
    return template.format(**values)


def preprocess_data(df: pd.DataFrame, embedding_strategy: str = "full") -> pd.DataFrame:
    """
    Limpia y valida el dataset con todos los campos disponibles.
    
    Args:
        df: DataFrame crudo del dataset
        enhanced_embedding: Si True, usa más campos para embeddings
    """
    print(f"🧹 Preprocesando dataset: {len(df)} registros iniciales")
    
    # Paso 1: Filtrar nulls críticos
    df_clean = df.dropna(subset=["plot outline", "title"]).copy()
    print(f"   → Después de eliminar nulls: {len(df_clean)} registros")
    
    # Paso 2: Validar con Pydantic (solo warnings, no bloqueante)
    valid_mask = df_clean.apply(lambda row: validate_row(row.to_dict()), axis=1)
    df_valid = df_clean[valid_mask].reset_index(drop=True)
    print(f"   → Después de validación: {len(df_valid)} registros")
    
    # Paso 3: Seleccionar y limpiar columnas
    available_cols = [c for c in COLUMNS_TO_KEEP if c in df_valid.columns]
    df_processed = df_valid[available_cols].copy()
    
    # Paso 4: Crear campos derivados útiles
    df_processed["main_cast"] = df_valid["cast"].apply(lambda x: extract_main_cast(x, 5))
    df_processed["runtime_minutes"] = df_valid["runtimes"].apply(parse_runtime)
    df_processed["main_genre"] = df_valid["genres"].str.split(",").str[0].str.strip()
    df_processed["decade"] = (df_valid["year"] // 10 * 10).astype("Int64")
    
    # Paso 5: Build embedding text using selected strategy
    strategy_config = EMBEDDING_STRATEGIES.get(embedding_strategy, EMBEDDING_STRATEGIES["full"])
    print(f"   → Usando estrategia de embedding: {strategy_config['name']}")
    print(f"     Campos: {strategy_config['fields']}")
    
    df_processed["text_for_embedding"] = df_processed.apply(
        lambda row: build_embedding_text(row, embedding_strategy), 
        axis=1
    )
    
    # Store which strategy was used
    df_processed.attrs["embedding_strategy"] = embedding_strategy
    
    # Paso 6: Guardar resultado procesado
    df_processed.to_parquet(MOVIES_PARQUET, index=False)
    print(f"✅ Dataset procesado guardado en: {MOVIES_PARQUET}")
    print(f"   Columnas: {len(df_processed.columns)}")
    print(f"   Registros: {len(df_processed)}")
    
    return df_processed


def get_dataset_stats(df: pd.DataFrame) -> dict:
    """Genera estadísticas del dataset"""
    stats = {
        "total_movies": len(df),
        "year_range": {
            "min": int(df["year"].min()) if "year" in df else None,
            "max": int(df["year"].max()) if "year" in df else None,
        },
        "avg_rating": float(df["rating"].mean()) if "rating" in df else None,
        "avg_runtime": float(df["runtime_minutes"].mean()) if "runtime_minutes" in df else None,
        "top_genres": df["main_genre"].value_counts().head(10).to_dict() if "main_genre" in df else {},
        "top_directors": df["director"].value_counts().head(10).to_dict() if "director" in df else {},
        "top_countries": df["countries"].value_counts().head(10).to_dict() if "countries" in df else {},
        "movies_by_decade": df["decade"].value_counts().sort_index().to_dict() if "decade" in df else {},
    }
    return stats

