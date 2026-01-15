from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi.errors import RateLimitExceeded

from src.api.middleware import (
    log_requests_middleware,
    limiter,
    rate_limit_exceeded_handler
)
from src.api.exceptions import (
    validation_exception_handler,
    general_exception_handler
)
from src.api.routes import recommendations, health, clusters
from src.api.dependencies import get_recommender
import logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan events - Se ejecuta al iniciar y cerrar la API
    """
    # Startup
    logger.info("🚀 Iniciando Movie Recommender API...")
    
    try:
        # Pre-cargar el modelo (singleton)
        logger.info("⏳ Pre-cargando modelo AI (esto puede tardar unos segundos)...")
        recommender = get_recommender()
        logger.info(f"✅ Sistema listo (Supabase + Vector Model)")
    except Exception as e:
        logger.error(f"❌ Error cargando sistema: {e}")
        raise
    
    yield  # La API está corriendo
    
    # Shutdown
    logger.info("🛑 Cerrando Movie Recommender API...")


# Instancia de FastAPI
app = FastAPI(
    title="Movie Recommender API",
    description="Sistema de recomendación de películas basado en embeddings vectoriales con FAISS",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",  # Swagger UI
    redoc_url="/redoc",  # ReDoc
    openapi_url="/openapi.json"
)

# Rate limiter state
app.state.limiter = limiter

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción: especificar dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging Middleware
app.middleware("http")(log_requests_middleware)

# Exception Handlers
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Registrar routers
# Registrar routers
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(recommendations.router, prefix="/api/v1", tags=["recommendations"])
# app.include_router(clusters.router, prefix="/api/v1", tags=["clusters"]) # Clustering depends on local files
# app.include_router(strategies.router, prefix="/api/v1", tags=["strategies"]) # Strategies depends on local files
from src.api.routes import logging as logging_route
app.include_router(logging_route.router, prefix="/api/v1", tags=["logs"])


@app.get("/", tags=["root"])
def root():
    """
    Endpoint raíz con información de la API
    """
    return {
        "name": "Movie Recommender API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/api/v1/health",
            "recommendations": "/api/v1/recommendations",
            "clusters": "/api/v1/clusters",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }
