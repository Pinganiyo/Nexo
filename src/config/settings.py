from pathlib import Path
from dotenv import load_dotenv
import os

# Cargar variables de entorno
load_dotenv()

# Paths principales
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_RAW_PATH = PROJECT_ROOT / os.getenv("DATA_RAW_PATH", "data/raw")
DATA_PROCESSED_PATH = PROJECT_ROOT / os.getenv("DATA_PROCESSED_PATH", "data/processed")

# Crear directorios si no existen
DATA_RAW_PATH.mkdir(parents=True, exist_ok=True)
DATA_PROCESSED_PATH.mkdir(parents=True, exist_ok=True)

# Archivos de datos
MOVIES_PARQUET = DATA_PROCESSED_PATH / "movies.parquet"
EMBEDDINGS_FILE = DATA_PROCESSED_PATH / "movie_embeddings.npy"
FAISS_INDEX_FILE = DATA_PROCESSED_PATH / "movie_index.faiss"

# Multi-strategy embedding files
EMBEDDINGS_DIR = DATA_PROCESSED_PATH / "embeddings"
EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)

def get_embedding_file(strategy: str) -> Path:
    """Get embedding file path for a specific strategy"""
    if strategy == "full":
        return EMBEDDINGS_FILE  # Default location for backward compatibility
    return EMBEDDINGS_DIR / f"embeddings_{strategy}.npy"

def get_index_file(strategy: str) -> Path:
    """Get FAISS index file path for a specific strategy"""
    if strategy == "full":
        return FAISS_INDEX_FILE  # Default location for backward compatibility
    return EMBEDDINGS_DIR / f"index_{strategy}.faiss"

def get_cluster_files(strategy: str) -> dict:
    """Get cluster-related file paths for a specific strategy"""
    if strategy == "full":
        return {
            "labels": DATA_PROCESSED_PATH / "cluster_labels.npy",
            "centroids": DATA_PROCESSED_PATH / "cluster_centroids.npy",
            "umap": DATA_PROCESSED_PATH / "umap_coords.npy",
        }
    return {
        "labels": EMBEDDINGS_DIR / f"cluster_labels_{strategy}.npy",
        "centroids": EMBEDDINGS_DIR / f"cluster_centroids_{strategy}.npy",
        "umap": EMBEDDINGS_DIR / f"umap_coords_{strategy}.npy",
    }

# Configuración del dataset
HF_DATASET_NAME = os.getenv("HF_DATASET_NAME", "timashan/movies-cinemagoer")

# Configuración del modelo de embeddings
# Configuración de Modelos
# "all-MiniLM-L6-v2" es rápido (384 dim), pero "all-mpnet-base-v2" (768 dim) es mucho mejor para semántica.
# Dado que generamos offline, la velocidad de inferencia no es crítica, priorizamos calidad.
EMBEDDING_MODEL = "all-mpnet-base-v2" 
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "64"))
EMBEDDING_DIMENSION = 768 # Actualizado para mpnet (era 384 para MiniLM)

# Configuración de FAISS
INDEX_TYPE = os.getenv("INDEX_TYPE", "flatIP")
