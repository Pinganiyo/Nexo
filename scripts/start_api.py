"""
Script para iniciar la API en producción
Ejecutar: python scripts/start_api.py
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import uvicorn
from src.config.settings import PROJECT_ROOT
import os

if __name__ == "__main__":
    # Configuración de producción
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    workers = int(os.getenv("API_WORKERS", "4"))
    log_level = os.getenv("LOG_LEVEL", "info").lower()
    reload = os.getenv("RELOAD", "False").lower() == "true"
    
    print("=" * 60)
    print("🚀 INICIANDO MOVIE RECOMMENDER API")
    print("=" * 60)
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   Workers: {workers}")
    print(f"   Log Level: {log_level}")
    print(f"   Hot Reload: {reload}")
    print("=" * 60)
    
    uvicorn.run(
        "src.api.app:app",
        host=host,
        port=port,
        workers=workers if not reload else 1,
        log_level=log_level,
        reload=reload,
        access_log=True
    )
