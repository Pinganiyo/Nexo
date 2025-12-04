"""
Script 1: Descargar dataset desde Hugging Face
Ejecutar: python scripts/01_download_data.py
"""
from src.data.downloader import download_dataset

if __name__ == "__main__":
    print("=" * 60)
    print("PASO 1: DESCARGA DE DATASET")
    print("=" * 60)
    
    df = download_dataset()
    print(f"\n📊 Preview del dataset:")
    print(df.head())
    print(f"\n📋 Info:")
    print(df.info())
