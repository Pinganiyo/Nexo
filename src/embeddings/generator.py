import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
from src.config.settings import (
    EMBEDDING_MODEL, 
    EMBEDDING_BATCH_SIZE, 
    EMBEDDINGS_FILE,
    MOVIES_PARQUET,
    get_embedding_file
)
from src.data.preprocessor import EMBEDDING_STRATEGIES, build_embedding_text


def generate_embeddings(df: pd.DataFrame = None, strategy: str = "full") -> np.ndarray:
    """
    Genera embeddings vectoriales del texto según la estrategia seleccionada.
    
    Args:
        df: DataFrame con datos de películas. Si es None, carga desde parquet.
        strategy: Estrategia de embedding a usar. Opciones:
            - "full": Todos los campos (título, director, cast, géneros, año, plot)
            - "genres_only": Solo géneros
            - "plot_only": Solo plot
            - "people": Director + Cast
            - "metadata": Título, géneros, año (sin plot)
            - "genres_decade": Géneros + década
            - "director_genres": Director + géneros
    
    Returns:
        np.ndarray: Matriz de embeddings (n_movies, 384)
    """
    if strategy not in EMBEDDING_STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy}. Available: {list(EMBEDDING_STRATEGIES.keys())}")
    
    if df is None:
        print(f"📂 Cargando dataset procesado desde {MOVIES_PARQUET}")
        df = pd.read_parquet(MOVIES_PARQUET)
    
    strategy_config = EMBEDDING_STRATEGIES[strategy]
    print(f"📊 Estrategia de embedding: {strategy_config['name']}")
    print(f"   Descripción: {strategy_config['description']}")
    print(f"   Campos: {strategy_config['fields']}")
    
    print(f"🤖 Cargando modelo de embeddings: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)
    
    # Build texts using the selected strategy
    print(f"🔄 Construyendo textos con estrategia '{strategy}'...")
    texts = df.apply(lambda row: build_embedding_text(row, strategy), axis=1).tolist()
    
    # Show sample
    print(f"   Ejemplo de texto: {texts[0][:200]}...")
    
    print(f"🔄 Generando {len(texts)} embeddings...")
    embeddings = model.encode(
        texts,
        batch_size=EMBEDDING_BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True  # Normaliza para usar producto interno como coseno
    )
    
    # Guardar embeddings en archivo específico de la estrategia
    output_file = get_embedding_file(strategy)
    np.save(output_file, embeddings)
    print(f"✅ Embeddings guardados en: {output_file}")
    print(f"   Shape: {embeddings.shape}")
    
    return embeddings


def generate_all_embeddings(df: pd.DataFrame = None) -> dict:
    """
    Genera embeddings para TODAS las estrategias disponibles.
    Útil para comparar diferentes clustering.
    
    Returns:
        dict: {strategy_name: embeddings_array}
    """
    if df is None:
        print(f"📂 Cargando dataset procesado desde {MOVIES_PARQUET}")
        df = pd.read_parquet(MOVIES_PARQUET)
    
    results = {}
    for strategy in EMBEDDING_STRATEGIES.keys():
        print(f"\n{'='*60}")
        print(f"Generando embeddings para: {strategy}")
        print(f"{'='*60}")
        results[strategy] = generate_embeddings(df, strategy)
    
    return results


def list_available_strategies() -> dict:
    """Lista todas las estrategias de embedding disponibles."""
    return {
        name: {
            "name": config["name"],
            "description": config["description"],
            "fields": config["fields"]
        }
        for name, config in EMBEDDING_STRATEGIES.items()
    }
