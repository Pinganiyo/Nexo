from datasets import load_dataset
import pandas as pd
from src.config.settings import HF_DATASET_NAME, DATA_RAW_PATH
from pathlib import Path


def download_dataset() -> pd.DataFrame:
    """
    Descarga el dataset desde Hugging Face y lo retorna como DataFrame.
    No guarda CSV raw para ahorrar espacio.
    """
    print(f"📥 Descargando dataset: {HF_DATASET_NAME}")
    
    try:
        dataset = load_dataset(HF_DATASET_NAME, split="train")
        df = dataset.to_pandas()
        
        print(f"✅ Dataset descargado: {len(df)} películas")
        print(f"   Columnas: {df.columns.tolist()}")
        
        return df
    
    except Exception as e:
        raise RuntimeError(f"❌ Error descargando dataset: {e}")
