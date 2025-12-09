"""
Script 3: Generar embeddings vectoriales
Ejecutar: python scripts/03_generate_embeddings.py
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.embeddings.generator import generate_embeddings

if __name__ == "__main__":
    print("=" * 60)
    print("PASO 3: GENERACIÓN DE EMBEDDINGS")
    print("=" * 60)
    
    embeddings = generate_embeddings()
    
    print(f"\n✅ Embeddings generados exitosamente")
    print(f"   Shape: {embeddings.shape}")
    print(f"   Dtype: {embeddings.dtype}")
    print(f"   Memoria: {embeddings.nbytes / 1024 / 1024:.2f} MB")
