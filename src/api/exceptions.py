"""
Exception handlers personalizados
"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
import logging

logger = logging.getLogger(__name__)


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handler para errores de validación de Pydantic
    """
    logger.warning(
        f"⚠️  Validation error en {request.url.path}",
        extra={
            "errors": exc.errors(),
            "body": exc.body
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "message": "Los datos enviados no son válidos",
            "details": exc.errors()
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """
    Handler para excepciones no manejadas
    """
    logger.error(
        f"❌ Unhandled exception en {request.url.path}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "client_ip": request.client.host
        },
        exc_info=True
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_server_error",
            "message": "Error interno del servidor. Contacta al administrador.",
            "detail": str(exc) if __debug__ else None  # Solo en desarrollo
        }
    )
