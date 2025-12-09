"""
Script para generar clusters de películas y pre-computar coordenadas UMAP

Uso:
    python scripts/08_generate_clusters.py [--n_clusters N] [--compute_umap] [--strategy STRATEGY]
    
Strategies:
    - full: All fields (title, director, cast, genres, year, plot)
    - genres_only: Only genres
    - plot_only: Only plot
    - people: Director + Cast
    - metadata: Title, genres, year (no plot)
    - genres_decade: Genres + decade
    - director_genres: Director + genres
"""
import sys
from pathlib import Path

# Configurar path del proyecto
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
import numpy as np
import pandas as pd
import plotly.express as px
from src.services.clustering import MovieClusterer
from src.data.preprocessor import EMBEDDING_STRATEGIES


def main():
    parser = argparse.ArgumentParser(description="Genera clusters de películas")
    parser.add_argument(
        "--n_clusters", 
        type=int, 
        default=30,
        help="Número de clusters (default: 30)"
    )
    parser.add_argument(
        "--strategy",
        type=str,
        default="full",
        choices=list(EMBEDDING_STRATEGIES.keys()),
        help="Embedding strategy to use for clustering (default: full)"
    )
    parser.add_argument(
        "--compute_umap",
        action="store_true",
        help="Calcular coordenadas UMAP para visualización (tarda ~3 min)"
    )
    parser.add_argument(
        "--find_optimal",
        action="store_true",
        help="Buscar número óptimo de clusters (tarda ~5 min)"
    )
    parser.add_argument(
        "--umap_samples",
        type=int,
        default=None,
        help="Número de muestras para UMAP (None = todas las películas)"
    )
    
    args = parser.parse_args()
    
    strategy_info = EMBEDDING_STRATEGIES[args.strategy]
    
    print("=" * 60)
    print("🎬 GENERADOR DE CLUSTERS DE PELÍCULAS")
    print("=" * 60)
    print(f"📊 Estrategia: {strategy_info['name']}")
    print(f"   Descripción: {strategy_info['description']}")
    print(f"   Campos: {strategy_info['fields']}")
    
    # Inicializar clusterer con la estrategia seleccionada
    clusterer = MovieClusterer(n_clusters=args.n_clusters, strategy=args.strategy)
    clusterer.load_data()
    
    # Buscar K óptimo si se solicita
    if args.find_optimal:
        print("\n" + "=" * 60)
        print("📊 BÚSQUEDA DE K ÓPTIMO")
        print("=" * 60)
        
        results = clusterer.find_optimal_clusters(k_range=(15, 50), step=5)
        
        # Visualizar resultados
        df_results = pd.DataFrame(results["all_results"])
        fig = px.line(
            df_results, 
            x="k", 
            y="silhouette",
            title="Silhouette Score vs Número de Clusters",
            markers=True
        )
        fig.add_vline(
            x=results["best_k"], 
            line_dash="dash", 
            line_color="red",
            annotation_text=f"Mejor K={results['best_k']}"
        )
        
        output_file = project_root / "data/processed/cluster_elbow.html"
        fig.write_html(str(output_file))
        print(f"📈 Gráfico guardado en: {output_file}")
        
        # Usar el K óptimo encontrado
        args.n_clusters = results["best_k"]
        clusterer.n_clusters = results["best_k"]
    
    # Entrenar clustering
    print("\n" + "=" * 60)
    print(f"🔄 ENTRENANDO CLUSTERING (K={args.n_clusters})")
    print("=" * 60)
    
    clusterer.fit(n_clusters=args.n_clusters)
    
    # Calcular silhouette score
    print("\n📊 Calculando métricas de calidad...")
    silhouette = clusterer.compute_silhouette_score()
    print(f"   Silhouette Score: {silhouette:.4f}")
    
    if silhouette > 0.3:
        print("   ✅ Buena separación de clusters")
    elif silhouette > 0.2:
        print("   ⚠️ Separación moderada")
    else:
        print("   ❌ Clusters solapados - considera ajustar K")
    
    # Calcular coordenadas UMAP si se solicita
    if args.compute_umap:
        print("\n" + "=" * 60)
        print("🗺️ CALCULANDO COORDENADAS UMAP")
        print("=" * 60)
        
        clusterer.compute_umap_coords(n_samples=args.umap_samples)
    
    # Guardar todo
    print("\n" + "=" * 60)
    print("💾 GUARDANDO ARTEFACTOS")
    print("=" * 60)
    
    clusterer.save()
    
    # Mostrar estadísticas de clusters
    print("\n" + "=" * 60)
    print("📈 ESTADÍSTICAS DE CLUSTERS")
    print("=" * 60)
    
    stats = clusterer.get_cluster_stats()
    
    print(f"\n{'Cluster':<10} {'Películas':<12} {'Género Dominante':<20} {'Año Promedio':<12}")
    print("-" * 60)
    
    for s in sorted(stats, key=lambda x: x['movie_count'], reverse=True)[:15]:
        year_str = f"{s['avg_year']:.0f}" if s['avg_year'] else "N/A"
        print(f"{s['cluster_id']:<10} {s['movie_count']:<12} {s['dominant_genre']:<20} {year_str:<12}")
    
    if len(stats) > 15:
        print(f"... y {len(stats) - 15} clusters más")
    
    # Generar visualización de clusters si tenemos UMAP
    if clusterer.umap_coords is not None:
        print("\n📊 Generando visualización de clusters...")
        
        n_viz = min(5000, len(clusterer.df))
        viz_data = []
        
        for idx in range(n_viz):
            movie = clusterer.df.iloc[idx]
            viz_data.append({
                "title": movie["title"],
                "year": movie.get("year"),
                "genres": str(movie.get("genres", ""))[:50],
                "cluster": f"Cluster {clusterer.labels[idx]}",
                "x": clusterer.umap_coords[idx, 0],
                "y": clusterer.umap_coords[idx, 1]
            })
        
        df_viz = pd.DataFrame(viz_data)
        
        fig = px.scatter(
            df_viz,
            x="x",
            y="y",
            color="cluster",
            hover_data=["title", "year", "genres"],
            title=f"Mapa de Clusters de Películas (K={args.n_clusters})",
            width=1200,
            height=800
        )
        
        fig.update_traces(marker=dict(size=6, opacity=0.7))
        fig.update_layout(template='plotly_dark')
        
        output_file = project_root / "data/processed/cluster_map.html"
        fig.write_html(str(output_file))
        print(f"✅ Visualización guardada en: {output_file}")
    
    print("\n" + "=" * 60)
    print("✅ CLUSTERING COMPLETADO")
    print("=" * 60)
    print("\nArchivos generados:")
    print(f"   - cluster_model.pkl")
    print(f"   - cluster_labels.npy")
    print(f"   - cluster_centroids.npy")
    if clusterer.umap_coords is not None:
        print(f"   - umap_coords.npy")
    print("\nPuedes ejecutar la API y el dashboard para ver los clusters.")


if __name__ == "__main__":
    main()
