import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from pathlib import Path

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

API_BASE = "http://localhost:8000/api/v1"
DATA_PATH = Path("data/processed")
EMBEDDINGS_PATH = DATA_PATH / "embeddings"

# Available embedding strategies
EMBEDDING_STRATEGIES = {
    "full": {"name": "Full Context", "description": "All fields (title, director, cast, genres, year, plot)", "fields": ["title", "director", "main_cast", "genres", "year", "plot outline"]},
    "genres_only": {"name": "Genres Only", "description": "Genre-based clustering", "fields": ["genres"]},
    "plot_only": {"name": "Plot Only", "description": "Story similarity", "fields": ["plot outline"]},
    "people": {"name": "People", "description": "Director + Cast clustering", "fields": ["director", "main_cast"]},
    "metadata": {"name": "Metadata", "description": "Title, genres, year (no plot)", "fields": ["title", "genres", "year"]},
    "genres_decade": {"name": "Genres + Decade", "description": "Era-genre analysis", "fields": ["genres", "decade"]},
    "director_genres": {"name": "Director + Genres", "description": "Auteur style clustering", "fields": ["director", "genres"]},
}

def get_available_strategies():
    """Check which strategies have embeddings generated"""
    available = []
    for strategy in EMBEDDING_STRATEGIES.keys():
        if strategy == "full":
            emb_file = DATA_PATH / "movie_embeddings.npy"
        else:
            emb_file = EMBEDDINGS_PATH / f"embeddings_{strategy}.npy"
        
        if emb_file.exists():
            available.append(strategy)
    return available

def get_cluster_data_for_strategy(strategy: str):
    """Load cluster data for a specific strategy"""
    if strategy == "full":
        labels_file = DATA_PATH / "cluster_labels.npy"
        centroids_file = DATA_PATH / "cluster_centroids.npy"
        umap_file = DATA_PATH / "umap_coords.npy"
    else:
        labels_file = EMBEDDINGS_PATH / f"cluster_labels_{strategy}.npy"
        centroids_file = EMBEDDINGS_PATH / f"cluster_centroids_{strategy}.npy"
        umap_file = EMBEDDINGS_PATH / f"umap_coords_{strategy}.npy"
    
    data = {"has_clusters": False, "has_umap": False}
    
    if labels_file.exists():
        data["labels"] = np.load(labels_file)
        data["has_clusters"] = True
        data["n_clusters"] = len(np.unique(data["labels"]))
    
    if centroids_file.exists():
        data["centroids"] = np.load(centroids_file)
    
    if umap_file.exists():
        data["umap_coords"] = np.load(umap_file)
        data["has_umap"] = True
    
    return data

# Sidebar con info del sistema
with st.sidebar:
    st.title("🎬 Movie Recommender")
    st.markdown("---")
    
    # Health check
    try:
        health = requests.get(f"{API_BASE}/health", timeout=5).json()
        st.success(f"✅ API Online")
        st.caption(f"Uptime: {health['uptime_seconds']:.0f}s")
        st.caption(f"Películas: {health.get('movies_indexed', 'N/A')}")
    except:
        st.error("❌ API Offline")
        st.caption("Inicia la API con: uvicorn src.api.app:app")
    
    st.markdown("---")
    
    # Available strategies
    st.subheader("📊 Estrategias")
    available_strategies = get_available_strategies()
    st.caption(f"{len(available_strategies)}/{len(EMBEDDING_STRATEGIES)} disponibles")
    
    for strategy in EMBEDDING_STRATEGIES.keys():
        if strategy in available_strategies:
            st.write(f"✅ {EMBEDDING_STRATEGIES[strategy]['name']}")
        else:
            st.write(f"⬜ {EMBEDDING_STRATEGIES[strategy]['name']}")
    
    st.markdown("---")
    
    # Cluster stats si está disponible
    try:
        cluster_stats = requests.get(f"{API_BASE}/clusters/stats", timeout=5).json()
        st.subheader("🎯 Clustering Activo")
        st.metric("Clusters", cluster_stats['n_clusters'])
        if cluster_stats.get('silhouette_score'):
            st.metric("Silhouette Score", f"{cluster_stats['silhouette_score']:.3f}")
        st.caption(f"Películas: {cluster_stats['total_movies']}")
    except:
        st.caption("⚠️ Clustering no disponible")

# Tabs principales
tab1, tab2, tab3, tab4 = st.tabs(["🔍 Búsqueda", "🎯 Clusters", "📊 Visualización", "🔬 Estrategias"])

# ============== TAB 1: BÚSQUEDA ==============
with tab1:
    st.header("🔍 Buscar Películas")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        query = st.text_input(
            "Describe la película que buscas",
            value="space alien thriller with horror elements",
            placeholder="Ej: detective murder mystery small town"
        )
    
    with col2:
        limit = st.slider("Resultados", 1, 20, 5)

    if st.button("🔍 Buscar", type="primary") or query:
        if len(query) >= 10:
            with st.spinner("🎥 Buscando películas..."):
                try:
                    response = requests.get(
                        f"{API_BASE}/recommendations/search",
                        params={"q": query, "limit": limit}
                    )
                    data = response.json()
                    
                    st.success(f"✨ {data['total_found']} películas encontradas")
                    
                    # Mostrar resultados en grid
                    for i, movie in enumerate(data['results'], 1):
                        with st.container():
                            col1, col2 = st.columns([3, 1])
                            
                            with col1:
                                year_str = f"({int(movie['year'])})" if movie['year'] else ""
                                st.subheader(f"{i}. {movie['title']} {year_str}")
                                st.markdown(f"**Géneros:** {movie['genres']}")
                                st.write(movie['plot_outline'][:300] + "..." if len(movie['plot_outline']) > 300 else movie['plot_outline'])
                            
                            with col2:
                                score_pct = movie['score'] * 100
                                st.metric("Match", f"{score_pct:.1f}%")
                            
                            st.divider()
                    
                    # Tabla con todos los resultados
                    if st.checkbox("📋 Ver tabla completa"):
                        df = pd.DataFrame(data['results'])
                        df['score'] = (df['score'] * 100).round(2)
                        st.dataframe(df, use_container_width=True)
                        
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.warning("La búsqueda debe tener al menos 10 caracteres")

# ============== TAB 2: CLUSTERS ==============
with tab2:
    st.header("🎯 Explorador de Clusters")
    
    try:
        # Cargar lista de clusters
        clusters_response = requests.get(f"{API_BASE}/clusters/", timeout=10)
        
        if clusters_response.status_code == 503:
            st.warning("⚠️ Modelo de clustering no disponible")
            st.info("Ejecuta el siguiente comando para generar clusters:")
            st.code("python scripts/08_generate_clusters.py --compute_umap", language="bash")
        elif clusters_response.status_code == 200:
            clusters_data = clusters_response.json()
            
            # Métricas generales
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Clusters", clusters_data['n_clusters'])
            with col2:
                total_movies = sum(c['movie_count'] for c in clusters_data['clusters'])
                st.metric("Total Películas", f"{total_movies:,}")
            with col3:
                avg_size = total_movies / clusters_data['n_clusters']
                st.metric("Promedio por Cluster", f"{avg_size:.0f}")
            
            st.markdown("---")
            
            # Dos columnas: selector y visualización
            col_left, col_right = st.columns([1, 2])
            
            with col_left:
                st.subheader("📋 Lista de Clusters")
                
                # Crear DataFrame para mostrar
                clusters_df = pd.DataFrame(clusters_data['clusters'])
                clusters_df = clusters_df.sort_values('movie_count', ascending=False)
                
                # Selector de cluster
                cluster_options = [
                    f"Cluster {c['cluster_id']}: {c['dominant_genre']} ({c['movie_count']} películas)"
                    for c in sorted(clusters_data['clusters'], key=lambda x: x['movie_count'], reverse=True)
                ]
                
                selected = st.selectbox("Selecciona un cluster", cluster_options)
                selected_cluster_id = int(selected.split(":")[0].replace("Cluster ", ""))
                
                # Mostrar estadísticas del cluster seleccionado
                cluster_info = next(c for c in clusters_data['clusters'] if c['cluster_id'] == selected_cluster_id)
                
                st.markdown("**Top Géneros:**")
                for genre_info in cluster_info['top_genres'][:5]:
                    st.write(f"• {genre_info['genre']}: {genre_info['count']}")
                
                if cluster_info.get('avg_year'):
                    st.write(f"**Año promedio:** {cluster_info['avg_year']:.0f}")
                
                year_range = cluster_info.get('year_range', {})
                if year_range.get('min') and year_range.get('max'):
                    st.write(f"**Rango:** {year_range['min']} - {year_range['max']}")
            
            with col_right:
                st.subheader(f"🎬 Películas del Cluster {selected_cluster_id}")
                
                # Cargar películas del cluster
                movies_response = requests.get(
                    f"{API_BASE}/clusters/{selected_cluster_id}",
                    params={"limit": 20, "sort_by_centrality": True}
                )
                
                if movies_response.status_code == 200:
                    movies_data = movies_response.json()
                    
                    st.caption(f"Mostrando las {len(movies_data['movies'])} películas más representativas de {movies_data['movie_count']} totales")
                    
                    for movie in movies_data['movies']:
                        year_str = f"({int(movie['year'])})" if movie['year'] else ""
                        st.markdown(f"**{movie['title']}** {year_str}")
                        st.caption(f"{movie['genres']}")
                        with st.expander("Ver sinopsis"):
                            st.write(movie['plot_outline'])
                else:
                    st.error("Error cargando películas del cluster")
            
            st.markdown("---")
            
            # Gráfico de distribución de tamaños de clusters
            st.subheader("📊 Distribución de Tamaños de Clusters")
            
            fig_sizes = px.bar(
                clusters_df.head(20),
                x='cluster_id',
                y='movie_count',
                color='dominant_genre',
                title="Películas por Cluster (Top 20)",
                labels={'cluster_id': 'Cluster ID', 'movie_count': 'Número de Películas', 'dominant_genre': 'Género Dominante'}
            )
            fig_sizes.update_layout(xaxis_tickmode='linear')
            st.plotly_chart(fig_sizes, use_container_width=True)
            
            # Gráfico de géneros dominantes
            genre_counts = clusters_df['dominant_genre'].value_counts()
            fig_genres = px.pie(
                values=genre_counts.values,
                names=genre_counts.index,
                title="Géneros Dominantes por Cluster"
            )
            st.plotly_chart(fig_genres, use_container_width=True)
        else:
            st.error(f"Error: {clusters_response.status_code}")
            
    except requests.exceptions.ConnectionError:
        st.error("❌ No se puede conectar a la API")
        st.info("Asegúrate de que la API está corriendo en http://localhost:8000")
    except Exception as e:
        st.error(f"Error: {e}")

# ============== TAB 3: VISUALIZACIÓN ==============
with tab3:
    st.header("📊 Mapa de Películas")
    
    viz_option = st.radio(
        "Tipo de visualización",
        ["🗺️ Mapa de Clusters (UMAP)", "🎯 Vecindario de Película"],
        horizontal=True
    )
    
    if viz_option == "🗺️ Mapa de Clusters (UMAP)":
        st.subheader("Mapa 2D de Clusters")
        
        n_samples = st.slider("Número de películas a visualizar", 500, 5000, 2000, step=500)
        
        if st.button("🗺️ Generar Mapa", type="primary"):
            with st.spinner("Cargando datos del mapa (puede tardar unos segundos)..."):
                try:
                    response = requests.get(
                        f"{API_BASE}/clusters/map/data",
                        params={"limit": n_samples},
                        timeout=30
                    )
                    
                    if response.status_code == 503:
                        st.warning("⚠️ Modelo de clustering no disponible")
                        st.info("Ejecuta: python scripts/08_generate_clusters.py --compute_umap")
                    elif response.status_code == 200:
                        map_data = response.json()
                        
                        if not map_data.get('has_umap_coords'):
                            st.warning("⚠️ Coordenadas UMAP no disponibles")
                            st.info("Ejecuta: python scripts/08_generate_clusters.py --compute_umap")
                        else:
                            df_map = pd.DataFrame(map_data['movies'])
                            
                            # Convertir cluster_id a string para colores discretos
                            df_map['cluster'] = df_map['cluster_id'].astype(str)
                            
                            fig = px.scatter(
                                df_map,
                                x='x',
                                y='y',
                                color='cluster',
                                hover_data=['title', 'year', 'genres'],
                                title=f"Mapa de Clusters ({len(df_map)} películas)",
                                labels={'cluster': 'Cluster ID'},
                                width=1000,
                                height=700
                            )
                            
                            fig.update_traces(marker=dict(size=5, opacity=0.7))
                            fig.update_layout(
                                template='plotly_dark',
                                showlegend=True,
                                legend=dict(
                                    orientation="v",
                                    yanchor="top",
                                    y=1,
                                    xanchor="left",
                                    x=1.02
                                )
                            )
                            
                            st.plotly_chart(fig, use_container_width=True)
                            
                            st.success(f"✅ Mostrando {len(df_map)} películas en {map_data['n_clusters']} clusters")
                    else:
                        st.error(f"Error: {response.status_code}")
                        
                except requests.exceptions.ConnectionError:
                    st.error("❌ No se puede conectar a la API")
                except Exception as e:
                    st.error(f"Error: {e}")
    
    else:  # Vecindario de Película
        st.subheader("Vecindario de una Película")
        
        col1, col2 = st.columns(2)
        with col1:
            movie_idx = st.number_input("Índice de película", min_value=0, max_value=25000, value=0)
        with col2:
            n_neighbors = st.slider("Número de vecinos", 5, 50, 20)
        
        if st.button("🎯 Visualizar Vecindario"):
            with st.spinner("Generando visualización..."):
                try:
                    response = requests.get(
                        f"{API_BASE}/recommendations/visualize/neighbors/{movie_idx}",
                        params={"n_neighbors": n_neighbors}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        df_viz = pd.DataFrame(data["movies"])
                        df_viz['tipo'] = df_viz['is_target'].map({True: '🎯 Película objetivo', False: 'Vecino'})
                        
                        fig = px.scatter(
                            df_viz,
                            x="x",
                            y="y",
                            color="tipo",
                            size=[15 if t else 8 for t in df_viz['is_target']],
                            hover_data=["title", "year", "genres"],
                            title=f"Vecindario de: {data['target_movie']}",
                            width=900,
                            height=600
                        )
                        
                        fig.update_layout(template='plotly_dark')
                        st.plotly_chart(fig, use_container_width=True)
                        
                        
                        # Mostrar lista de vecinos
                        st.subheader("🎬 Películas similares")
                        for movie in data["movies"][1:]:  # Excluir la película objetivo
                            year_str = f"({int(movie['year'])})" if movie['year'] else ""
                            st.write(f"• **{movie['title']}** {year_str} - {movie['genres']}")
                    else:
                        st.error(f"Error: {response.status_code}")
                        
                except Exception as e:
                    st.error(f"Error: {e}")

# ============== TAB 4: ESTRATEGIAS ==============
with tab4:
    st.header("🔬 Comparador de Estrategias de Embedding")
    
    st.markdown("""
    Diferentes estrategias de embedding capturan diferentes aspectos de las películas.
    Compara los clusters generados por cada estrategia para entender mejor tus datos.
    """)
    
    available = get_available_strategies()
    
    if len(available) == 0:
        st.warning("⚠️ No hay embeddings generados")
        st.info("Ejecuta el siguiente comando para generar embeddings:")
        st.code("python scripts/09_generate_strategy_embeddings.py --strategy genres_only", language="bash")
    else:
        # Strategy selector
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("📋 Estrategias Disponibles")
            
            selected_strategy = st.selectbox(
                "Selecciona una estrategia",
                available,
                format_func=lambda x: f"{EMBEDDING_STRATEGIES[x]['name']}"
            )
            
            # Show strategy info
            strategy_info = EMBEDDING_STRATEGIES[selected_strategy]
            st.markdown(f"**Descripción:** {strategy_info['description']}")
            st.markdown(f"**Campos usados:**")
            for field in strategy_info['fields']:
                st.write(f"  • {field}")
            
            # Check if clusters exist for this strategy
            cluster_data = get_cluster_data_for_strategy(selected_strategy)
            
            st.markdown("---")
            st.markdown("**Estado:**")
            if cluster_data["has_clusters"]:
                st.success(f"✅ {cluster_data['n_clusters']} clusters generados")
            else:
                st.warning("⚠️ Clusters no generados")
                st.code(f"python scripts/08_generate_clusters.py --strategy {selected_strategy} --n_clusters 15 --compute_umap", language="bash")
            
            if cluster_data["has_umap"]:
                st.success("✅ Coordenadas UMAP disponibles")
            else:
                st.warning("⚠️ UMAP no calculado")
        
        with col2:
            st.subheader(f"🗺️ Visualización: {strategy_info['name']}")
            
            if cluster_data["has_clusters"] and cluster_data["has_umap"]:
                # Load movie data
                try:
                    df_movies = pd.read_parquet(DATA_PATH / "movies.parquet")
                    
                    n_samples = st.slider("Películas a mostrar", 500, min(5000, len(df_movies)), 2000, step=500, key="strategy_samples")
                    
                    # Create visualization dataframe
                    viz_data = []
                    for idx in range(min(n_samples, len(df_movies))):
                        movie = df_movies.iloc[idx]
                        viz_data.append({
                            "title": movie["title"],
                            "year": movie.get("year"),
                            "genres": str(movie.get("genres", ""))[:50],
                            "cluster": f"Cluster {cluster_data['labels'][idx]}",
                            "cluster_id": int(cluster_data['labels'][idx]),
                            "x": cluster_data['umap_coords'][idx, 0],
                            "y": cluster_data['umap_coords'][idx, 1]
                        })
                    
                    df_viz = pd.DataFrame(viz_data)
                    
                    # Create scatter plot
                    fig = px.scatter(
                        df_viz,
                        x="x",
                        y="y",
                        color="cluster",
                        hover_data=["title", "year", "genres"],
                        title=f"Clusters usando '{strategy_info['name']}' ({len(df_viz)} películas)",
                        width=900,
                        height=600
                    )
                    
                    fig.update_traces(marker=dict(size=5, opacity=0.7))
                    fig.update_layout(
                        template='plotly_dark',
                        showlegend=True,
                        legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02)
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Cluster distribution chart
                    st.subheader("📊 Distribución de Clusters")
                    cluster_counts = df_viz['cluster_id'].value_counts().sort_index()
                    
                    fig_dist = px.bar(
                        x=cluster_counts.index,
                        y=cluster_counts.values,
                        labels={'x': 'Cluster ID', 'y': 'Películas'},
                        title="Películas por Cluster"
                    )
                    fig_dist.update_layout(template='plotly_dark')
                    st.plotly_chart(fig_dist, use_container_width=True)
                    
                    # Genre analysis per cluster
                    st.subheader("🎭 Géneros por Cluster")
                    
                    cluster_genres = df_viz.groupby('cluster_id')['genres'].apply(
                        lambda x: pd.Series([g.strip() for genres in x for g in str(genres).split(',')]).value_counts().head(3).to_dict()
                    ).to_dict()
                    
                    genre_table = []
                    for cluster_id, genres in cluster_genres.items():
                        top_genres = ", ".join([f"{g}" for g in list(genres.keys())[:3]])
                        genre_table.append({
                            "Cluster": cluster_id,
                            "Top Géneros": top_genres,
                            "Películas": cluster_counts.get(cluster_id, 0)
                        })
                    
                    st.dataframe(pd.DataFrame(genre_table), use_container_width=True)
                    
                except Exception as e:
                    st.error(f"Error cargando datos: {e}")
            
            elif cluster_data["has_clusters"] and not cluster_data["has_umap"]:
                st.info("Los clusters están generados pero no las coordenadas UMAP para visualización.")
                st.code(f"python scripts/08_generate_clusters.py --strategy {selected_strategy} --compute_umap", language="bash")
            
            else:
                st.info("Genera clusters para esta estrategia para ver la visualización.")
        
        st.markdown("---")
        
        # Strategy comparison section
        st.subheader("📊 Comparar Estrategias")
        
        # Get all strategies with clusters
        strategies_with_clusters = []
        for strat in available:
            data = get_cluster_data_for_strategy(strat)
            if data["has_clusters"]:
                strategies_with_clusters.append({
                    "strategy": strat,
                    "name": EMBEDDING_STRATEGIES[strat]['name'],
                    "n_clusters": data['n_clusters'],
                    "has_umap": data['has_umap']
                })
        
        if len(strategies_with_clusters) >= 2:
            comparison_df = pd.DataFrame(strategies_with_clusters)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Estrategias con Clusters:**")
                st.dataframe(comparison_df[['name', 'n_clusters', 'has_umap']], use_container_width=True)
            
            with col2:
                # Side-by-side comparison selector
                st.markdown("**Comparación lado a lado:**")
                
                compare_strategies = st.multiselect(
                    "Selecciona 2 estrategias para comparar",
                    [s['strategy'] for s in strategies_with_clusters],
                    default=[strategies_with_clusters[0]['strategy']] if len(strategies_with_clusters) > 0 else [],
                    max_selections=2,
                    format_func=lambda x: EMBEDDING_STRATEGIES[x]['name']
                )
                
                if len(compare_strategies) == 2:
                    st.markdown("Ver mapas lado a lado arriba seleccionando cada estrategia")
        else:
            st.info("Genera clusters para al menos 2 estrategias para compararlas.")
            st.code("python scripts/09_generate_strategy_embeddings.py --all", language="bash")
            st.code("python scripts/08_generate_clusters.py --strategy genres_only --n_clusters 15 --compute_umap", language="bash")