import pandas as pd
import csv
from pathlib import Path

MOVIES_DIR = Path("c:/VsPrograms/FilmRecommender/MOVIES")
BASICS_FILE = MOVIES_DIR / "title.basics.tsv"
RATINGS_FILE = MOVIES_DIR / "title.ratings.tsv"

def analyze_imdb_dataset():
    print("[INFO] Analizando dataset IMDb (chunked scan)...")
    
    # Check if files exist
    if not RATINGS_FILE.exists() or not BASICS_FILE.exists():
        print(f"[ERROR] No se encontraron archivos en {MOVIES_DIR}")
        return

    # 1. Analizar Ratings para filtrar "basura" (peliculas con pocos votos)
    print(f"[INFO] Leyendo {RATINGS_FILE}...")
    
    significant_movies = set()
    MIN_VOTES = 500
    
    total_ratings = 0
    kept_ratings = 0
    
    # Usamos low_memory/chunks para no explotar la RAM
    chunksize = 100_000
    try:
        for chunk in pd.read_csv(RATINGS_FILE, sep='\t', chunksize=chunksize, quoting=csv.QUOTE_NONE):
            total_ratings += len(chunk)
            # Filtrar
            try:
                # Handle non-numeric gracefully just in case
                chunk['numVotes'] = pd.to_numeric(chunk['numVotes'], errors='coerce').fillna(0)
                mask = chunk['numVotes'] >= MIN_VOTES
                kept = chunk[mask]
                significant_movies.update(kept['tconst'].tolist())
                kept_ratings += len(kept)
            except Exception as e:
                print(f"Error filtering chunk: {e}")
            
            if total_ratings % 1_000_000 == 0:
                print(f"   Processed {total_ratings:,} ratings... found {kept_ratings:,} significant so far.")
    except Exception as e:
        print(f"[ERROR] reading ratings: {e}")
        return

    print(f"[OK] Analisis de Ratings terminado.")
    print(f"   Total items con rating: {total_ratings:,}")
    print(f"   Items significativos (> {MIN_VOTES} votos): {len(significant_movies):,}")
    
    # 2. Analizar Basics para ver cuantos de esos son Peliculas
    print(f"\n[INFO] Cruzando con {BASICS_FILE}...")
    
    final_movies_count = 0
    movie_types = {}
    
    total_basics = 0
    
    try:
        for chunk in pd.read_csv(BASICS_FILE, sep='\t', chunksize=chunksize, quoting=csv.QUOTE_NONE, low_memory=False):
            # chunk keys: tconst, titleType, primaryTitle, ...
            mask_sig = chunk['tconst'].isin(significant_movies)
            relevant_chunk = chunk[mask_sig]
            
            if not relevant_chunk.empty:
                # Contar tipos (movie, tvSeries, etc)
                counts = relevant_chunk['titleType'].value_counts()
                for k, v in counts.items():
                    movie_types[k] = movie_types.get(k, 0) + v
                
                # Contar "movies" puras
                final_movies_count += len(relevant_chunk[relevant_chunk['titleType'] == 'movie'])
            
            total_basics += len(chunk)
            if total_basics % 1_000_000 == 0:
                 print(f"   Scanned {total_basics:,} titles...")
    except Exception as e:
        print(f"[ERROR] reading basics: {e}")
        return

    print("\n[RESUMEN DEL NUEVO DATASET (Potencial)]")
    print(f"   Total entradas crudas: {total_basics:,}")
    print(f"   Entradas con > {MIN_VOTES} votos: {len(significant_movies):,}")
    print("-" * 30)
    print("   Desglose por Tipo (top 5):")
    for k, v in sorted(movie_types.items(), key=lambda item: item[1], reverse=True)[:5]:
        print(f"   - {k}: {v:,}")
    print("-" * 30)
    print(f"[CANDIDATAS] Peliculas Puras ('movie') candidatas: {final_movies_count:,}")
    print(f"   (Comparado con dataset actual: ~6,000)")
    
    missing_plots_warning = """
    [ADVERTENCIA IMPORTANTE]
    Este dataset (IMDb Official) NO contiene sinopsis/plots.
    Si migramos a este dataset unicamente:
    1. Perderemos la busqueda semantica ("pelicula sobre aliens...") para la mayoria de los titulos.
    2. Ganaremos un catalogo masivo (Metadata, Actores, Generos).
    
    SOLUCION RECOMENDADA:
    Usar este dataset para ENRIQUECER el actual y expandir el catalogo,
    pero aceptando que las peliculas nuevas solo seran buscables por metadatos.
    """
    print(missing_plots_warning)

if __name__ == "__main__":
    analyze_imdb_dataset()
