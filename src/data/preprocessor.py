import pandas as pd
from typing import List
from src.models.movie import MovieCreate
from src.config.settings import MOVIES_PARQUET


def validate_row(row: dict) -> bool:
    """Valida una fila usando Pydantic"""
    try:
        MovieCreate(**row)
        return True
    except:
        return False


def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Limpia y valida el dataset:
    """
    print(f"🧹 Preprocesando dataset: {len(df)} registros iniciales")
    
    # Paso 1: Filtrar nulls críticos
    df_clean = df.dropna(subset=["plot outline", "title"]).copy()
    print(f"   → Después de eliminar nulls: {len(df_clean)} registros")
    
    # Paso 2: Validar con Pydantic (solo warnings, no bloqueante)
    valid_mask = df_clean.apply(lambda row: validate_row(row.to_dict()), axis=1)
    df_valid = df_clean[valid_mask].reset_index(drop=True)
    print(f"   → Después de validación: {len(df_valid)} registros")
    
    # Paso 3: Enriquecer texto para embeddings
    df_valid["text_for_embedding"] = (
        df_valid["title"].astype(str) + ". " +
        df_valid["genres"].fillna("").astype(str) + ". " +
        "Year: " + df_valid["year"].fillna(0).astype(int).astype(str) + ". " +
        df_valid["plot outline"].astype(str)
    )
    
    # Paso 4: Guardar resultado procesado
    df_valid.to_parquet(MOVIES_PARQUET, index=False)
    print(f"✅ Dataset procesado guardado en: {MOVIES_PARQUET}")
    
    return df_valid
