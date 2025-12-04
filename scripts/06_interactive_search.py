import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.recommender import MovieRecommender

def main():
    print("🎬 Movie Recommender - Búsqueda Interactiva")
    print("=" * 60)
    
    recommender = MovieRecommender()
    
    while True:
        print("\n📝 Describe la película que buscas (o 'exit' para salir):")
        query = input(">> ").strip()
        
        if query.lower() in ['exit', 'quit', 'salir']:
            print("👋 ¡Hasta luego!")
            break
        
        if len(query) < 10:
            print("⚠️  La descripción debe tener al menos 10 caracteres")
            continue
        
        print("\n🔍 Buscando películas similares...\n")
        results = recommender.recommend(query, top_k=5)
        
        for i, movie in enumerate(results, 1):
            print(f"{i}. {movie.title} ({movie.year}) - Score: {movie.score:.4f}")
            print(f"   Géneros: {movie.genres}")
            print(f"   Trama: {movie.plot_outline[:120]}...\n")

if __name__ == "__main__":
    main()
