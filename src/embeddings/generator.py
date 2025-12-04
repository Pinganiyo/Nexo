import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
from src.config.settings import (
    EMBEDDING_MODEL, 
    EMBEDDING_BATCH_SIZE, 
    EMBEDDINGS_FILE,
    MOVIES_PARQUET
)


def generate_embeddings(df: pd.DataFrame = None) -> np.ndarray:
    """
    Genera embeddings vectoriales del texto enriquecido.
    Si no se pasa df, carga desde parquet procesado.
    """
    if df is None:
        print(f"📂 Cargando dataset procesado desde {MOVIES_PARQUET}")
        df = pd.read_parquet(MOVIES_PARQUET)
    
    print(f"🤖 Cargando modelo de embeddings: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)
    
    texts = df["text_for_embedding"].tolist()
    
    print(f"🔄 Generando {len(texts)} embeddings...")
    embeddings = model.encode(
        texts,
        batch_size=EMBEDDING_BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True  # Normaliza para usar producto interno como coseno
    )
    
    # Guardar embeddings
    np.save(EMBEDDINGS_FILE, embeddings)
    print(f"✅ Embeddings guardados en: {EMBEDDINGS_FILE}")
    print(f"   Shape: {embeddings.shape}")
    
    return embeddings
