"""
Script 5: Test del sistema de recomendación
Ejecutar: python scripts/05_test_recommender.py
"""
from src.services.recommender import MovieRecommender

if __name__ == "__main__":
    print("=" * 60)
    print("PASO 5: TEST DE RECOMENDACIONES")
    print("=" * 60)
    
    # Inicializar sistema
    recommender = MovieRecommender()
    
    # Test 1: Recomendación por descripción libre
    print("\n🔍 Test 1: Búsqueda por descripción")
    query = "A group of teenagers at a summer camp learning about friendship"
    results = recommender.recommend(query, top_k=5)
    
    print(f"\nQuery: '{query}'")
    print(f"\nTop 5 recomendaciones:")
    for i, movie in enumerate(results, 1):
        print(f"\n{i}. {movie.title} ({movie.year})")
        print(f"   Score: {movie.score:.4f}")
        print(f"   Genres: {movie.genres}")
        print(f"   Plot: {movie.plot_outline[:150]}...")
    
    # Test 2: Recomendación basada en película específica
    print("\n" + "=" * 60)
    print("🔍 Test 2: Películas similares a una del catálogo")
    similar_movies = recommender.recommend_by_movie_id(0, top_k=3)
    
    print(f"\nPelículas similares a: {recommender.df.iloc[0]['title']}")
    for i, movie in enumerate(similar_movies, 1):
        print(f"\n{i}. {movie.title} ({movie.year}) - Score: {movie.score:.4f}")
