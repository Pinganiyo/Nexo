"""
Script 2: Limpiar y validar dataset
Ejecutar: python scripts/02_preprocess_data.py
"""
from src.data.downloader import download_dataset
from src.data.preprocessor import preprocess_data

if __name__ == "__main__":
    print("=" * 60)
    print("PASO 2: PREPROCESAMIENTO Y VALIDACIÓN")
    print("=" * 60)
    
    # Descargar dataset raw
    df_raw = download_dataset()
    
    # Limpiar y validar
    df_clean = preprocess_data(df_raw)
    
    print(f"\n✅ Pipeline completado:")
    print(f"   Registros iniciales: {len(df_raw)}")
    print(f"   Registros finales: {len(df_clean)}")
    print(f"   Tasa de retención: {len(df_clean)/len(df_raw)*100:.2f}%")
