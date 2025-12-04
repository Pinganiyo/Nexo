"""
Endpoints de health check y métricas
"""
from fastapi import APIRouter, Depends
from src.api.dependencies import get_recommender
from src.services.recommender import MovieRecommender
import psutil
import time

router = APIRouter(prefix="/health")

start_time = time.time()


@router.get("")
def health_check():
    """
    Health check básico
    """
    uptime = time.time() - start_time
    
    return {
        "status": "healthy",
        "uptime_seconds": round(uptime, 2),
        "service": "movie-recommender"
    }


@router.get("/detailed")
def detailed_health(recommender: MovieRecommender = Depends(get_recommender)):
    """
    Health check con métricas del sistema
    """
    memory = psutil.virtual_memory()
    
    return {
        "status": "healthy",
        "uptime_seconds": round(time.time() - start_time, 2),
        "service": "movie-recommender",
        "system": {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_used_mb": round(memory.used / 1024 / 1024, 2),
            "memory_percent": memory.percent
        },
        "recommender": {
            "movies_indexed": len(recommender.df),
            "embedding_dimension": recommender.embeddings.shape[1],
            "index_total_vectors": recommender.index.ntotal
        }
    }
