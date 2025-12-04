"""
Middleware para logging, rate limiting y manejo de errores
"""
import logging
import time
from fastapi import Request, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Configurar logging estructurado
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Rate limiter (límite por IP)
limiter = Limiter(key_func=get_remote_address)


async def log_requests_middleware(request: Request, call_next):
    """
    Middleware para logging de todas las requests
    """
    start_time = time.time()
    
    # Info de request
    logger.info(
        f"→ {request.method} {request.url.path}",
        extra={
            "client_ip": request.client.host,
            "method": request.method,
            "path": request.url.path
        }
    )
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Log de respuesta exitosa
        logger.info(
            f"← {request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s",
            extra={
                "status_code": response.status_code,
                "process_time": process_time
            }
        )
        
        # Añadir header con tiempo de procesamiento
        response.headers["X-Process-Time"] = str(process_time)
        return response
    
    except Exception as exc:
        process_time = time.time() - start_time
        
        # Log de error con traceback
        logger.error(
            f"✗ {request.method} {request.url.path} - ERROR - {process_time:.3f}s",
            extra={
                "path": request.url.path,
                "method": request.method,
                "client_ip": request.client.host,
                "error": str(exc)
            },
            exc_info=True  # Incluye stack trace
        )
        
        # Re-lanzar para que lo manejen los exception handlers
        raise


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """
    Handler personalizado para rate limit exceeded
    """
    logger.warning(
        f"⚠️  Rate limit exceeded: {request.client.host} - {request.url.path}"
    )
    
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "error": "rate_limit_exceeded",
            "message": "Demasiadas peticiones. Intenta de nuevo en unos segundos.",
            "detail": str(exc.detail)
        }
    )
