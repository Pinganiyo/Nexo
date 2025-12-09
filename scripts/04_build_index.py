"""
Script 4: Construir índice FAISS
Ejecutar: python scripts/04_build_index.py
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.embeddings.indexer import build_faiss_index

if __name__ == "__main__":
    print("=" * 60)
    print("PASO 4: CONSTRUCCIÓN DE ÍNDICE FAISS")
    print("=" * 60)
    
    index = build_faiss_index()
    
    print(f"\n✅ Índice FAISS construido exitosamente")
    print(f"   Total de vectores: {index.ntotal}")
    print(f"   Tipo de métrica: Inner Product (normalizado = cosine)")
