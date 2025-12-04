import faiss
import numpy as np
from src.config.settings import (
    EMBEDDINGS_FILE,
    FAISS_INDEX_FILE,
    EMBEDDING_DIMENSION
)


def build_faiss_index(embeddings: np.ndarray = None) -> faiss.Index:
    """
    Construye índice FAISS para búsqueda vectorial eficiente.
    Usa IndexFlatIP (producto interno) ya que vectores están normalizados.
    """
    if embeddings is None:
        print(f"📂 Cargando embeddings desde {EMBEDDINGS_FILE}")
        embeddings = np.load(EMBEDDINGS_FILE)
    
    print(f"🔨 Construyendo índice FAISS...")
    print(f"   Tipo: IndexFlatIP (exacto, no aproximado)")
    print(f"   Dimensión: {embeddings.shape[1]}")
    print(f"   Vectores: {embeddings.shape[0]}")
    
    # Crear índice
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings.astype("float32"))
    
    # Guardar índice
    faiss.write_index(index, str(FAISS_INDEX_FILE))
    print(f"✅ Índice FAISS guardado en: {FAISS_INDEX_FILE}")
    
    return index
