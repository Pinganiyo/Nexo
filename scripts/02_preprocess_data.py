"""
Script 2: Limpiar y validar dataset
Ejecutar: python scripts/02_preprocess_data.py
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.data.downloader import download_dataset
from src.data.preprocessor import preprocess_data, get_dataset_stats

if __name__ == "__main__":
    print("=" * 60)
    print("PASO 2: PREPROCESAMIENTO Y VALIDACIÓN")
    print("=" * 60)
    
    # Descargar dataset raw
    df_raw = download_dataset()
    
    # Limpiar y validar con embedding enriquecido
    df_clean = preprocess_data(df_raw, enhanced_embedding=True)
    
    print(f"\n✅ Pipeline completado:")
    print(f"   Registros iniciales: {len(df_raw)}")
    print(f"   Registros finales: {len(df_clean)}")
    print(f"   Tasa de retención: {len(df_clean)/len(df_raw)*100:.2f}%")
    
    # Mostrar estadísticas
    print("\n" + "=" * 60)
    print("ESTADÍSTICAS DEL DATASET")
    print("=" * 60)
    stats = get_dataset_stats(df_clean)
    print(f"Total películas: {stats['total_movies']}")
    print(f"Rango de años: {stats['year_range']['min']} - {stats['year_range']['max']}")
    if stats['avg_rating']:
        print(f"Rating promedio: {stats['avg_rating']:.2f}")
    if stats['avg_runtime']:
        print(f"Duración promedio: {stats['avg_runtime']:.0f} min")
    
    print("\nTop 5 géneros:")
    for genre, count in list(stats['top_genres'].items())[:5]:
        print(f"   {genre}: {count}")
    
    print("\nTop 5 directores:")
    for director, count in list(stats['top_directors'].items())[:5]:
        print(f"   {director}: {count}")
