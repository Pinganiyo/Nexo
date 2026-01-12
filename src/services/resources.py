import pandas as pd
from sentence_transformers import SentenceTransformer
from src.config.settings import MOVIES_PARQUET, EMBEDDING_MODEL
import logging

logger = logging.getLogger(__name__)

class GlobalResources:
    _instance = None
    
    def __init__(self):
        self._df = None
        self._model = None
        
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = GlobalResources()
        return cls._instance
    
    def get_movies_df(self) -> pd.DataFrame:
        """Singleton access to the Movies DataFrame"""
        if self._df is None:
            logger.info(f"📂 Loading shared Movies DataFrame from {MOVIES_PARQUET}")
            self._df = pd.read_parquet(MOVIES_PARQUET)
        return self._df

    def get_model(self) -> SentenceTransformer:
        """Singleton access to the SentenceTransformer Model"""
        if self._model is None:
            logger.info(f"🤖 Loading shared Model: {EMBEDDING_MODEL}")
            self._model = SentenceTransformer(EMBEDDING_MODEL)
        return self._model

# Global accessor
resources = GlobalResources.get_instance()
