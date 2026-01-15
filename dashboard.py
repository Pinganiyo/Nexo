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

# Dashboard upgraded with Dynamic Strategies
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import numpy as np
from pathlib import Path
import time

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

API_BASE = "http://localhost:8000/api/v1"
DATA_PATH = Path("data/processed")
EMBEDDINGS_PATH = DATA_PATH / "embeddings"

# --- Helper Functions ---
def get_strategies_from_api():
    try:
        response = requests.get(f"{API_BASE}/strategies/")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return {}

def get_strategy_status(strategy: str):
    """Check if embeddings exist for a strategy"""
    if strategy == "full":
        return (DATA_PATH / "movie_embeddings.npy").exists()
    return (EMBEDDINGS_PATH / f"embeddings_{strategy}.npy").exists()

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
    
    if umap_file.exists():
        data["umap_coords"] = np.load(umap_file)
        data["has_umap"] = True
    
    return data

# Load strategies
EMBEDDING_STRATEGIES = get_strategies_from_api()

# Sidebar
with st.sidebar:
    st.title("🎬 Movie Recommender")
    st.caption("v2.0 - Hybrid & Dynamic")
    st.markdown("---")
    
    # Health check
    try:
        health = requests.get(f"{API_BASE}/health", timeout=2).json()
        st.success(f"✅ API Online")
        st.caption(f"Películas: {health.get('movies_indexed', 'N/A')}")
    except:
        st.error("❌ API Offline")
        st.caption("Inicia la API con: uvicorn src.api.app:app")
    
    st.markdown("---")
    if  st.button("🔄 Recargar Estrategias"):
        st.experimental_rerun()

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["🔍 Búsqueda", "🎯 Clusters", "📊 Visualización", "🔬 Comparar", "🛠️ Creador"])

# ============== TAB 1: BÚSQUEDA ==============
with tab1:
    st.header("🔍 Buscar Películas")
    
    # Row 1: Query Input (Full Width)
    query = st.text_input(
        "Describe la película que buscas", 
        value="space alien thriller with horror elements"
    )

    # Row 2: Controls
    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        # Filter strategies that have embeddings available
        available_strats = [k for k in EMBEDDING_STRATEGIES.keys() if get_strategy_status(k)]
        if not available_strats: available_strats = ["optimized"] # Fallback
        
        # Default to 'optimized' if available, else first one
        default_idx = available_strats.index("optimized") if "optimized" in available_strats else 0
        
        search_strategy = st.selectbox(
            "🧠 Estrategia de IA",
            options=available_strats,
            index=default_idx,
            format_func=lambda x: EMBEDDING_STRATEGIES.get(x, {}).get('name', x)
        )
    
    with c2:
        # quality_weight = st.slider("⚖️ Calidad vs Similitud", 0.0, 1.0, 0.3, help="0=Solo Plot, 1=Solo Rating")
        st.info("⚖️ Calidad: 0.35 (Fijo)")
        quality_weight = 0.35
        
    with c3:    
        limit = st.slider("Resultados", 1, 20, 5)

    if st.button("🔍 Buscar", type="primary") or query:
        if len(query) >= 2: # Min length lowered
            with st.spinner(f"🎥 Buscando con {EMBEDDING_STRATEGIES[search_strategy]['name']}..."):
                try:
                    response = requests.get(
                        f"{API_BASE}/recommendations/search",
                        params={
                            "q": query, 
                            "limit": limit, 
                            "quality_weight": quality_weight,
                            "strategy": search_strategy
                        }
                    )
                    data = response.json()
                    st.success(f"✨ {data['total_found']} películas encontradas")
                    
                    for i, movie in enumerate(data['results'], 1):
                        with st.container():
                            colA, colB = st.columns([4, 1])
                            with colA:
                                year_str = f"({int(movie['year'])})" if movie['year'] else ""
                                st.subheader(f"{i}. {movie['title']} {year_str}")
                                st.caption(f"Géneros: {movie['genres']}")
                                st.write(movie['plot_outline'])
                            with colB:
                                score_pct = movie['score'] * 100
                                st.metric("Match Score", f"{score_pct:.1f}%")
                            st.divider()
                except Exception as e:
                    st.error(f"Error: {e}")

# ============== TAB 4: COMPARAR ESTRATEGIAS ==============
with tab4:
    st.header("🔬 Comparador de Estrategias")
    
    # Initialize session state for selection
    if "selected_movie_title" not in st.session_state:
        st.session_state.selected_movie_title = None
    
    available_strategies = [k for k in EMBEDDING_STRATEGIES.keys() if get_strategy_status(k)]
    
    if not available_strategies:
        st.warning("No hay estrategias generadas aún.")
    else:
        # Multi-select for comparing
        selected_to_compare = st.multiselect(
            "Selecciona estrategias para comparar visualmente (Max 2)", 
            available_strategies,
            default=available_strategies[:2] if len(available_strategies) >= 2 else available_strategies,
            max_selections=2,
            format_func=lambda x: f"{EMBEDDING_STRATEGIES[x]['name']} ({x})"
        )
        
        # Display selected movie info
        if st.session_state.selected_movie_title:
            st.info(f"📍 Película seleccionada: **{st.session_state.selected_movie_title}**")
            if st.button("❌ Limpiar selección"):
                st.session_state.selected_movie_title = None
                st.rerun()
        
        if len(selected_to_compare) > 0:
            # Load common data ONCE to ensure consistency
            df_movies = pd.read_parquet(DATA_PATH / "movies.parquet")
            
            # --- FILTERING CONTROLS ---
            # 1. Expand genres for filter list
            all_genres = sorted(list(set(
                [g.strip() for sublist in df_movies['genres'].astype(str).str.split(',') for g in sublist]
            )))
            
            filter_cols = st.columns([2, 2])
            with filter_cols[0]:
                selected_genres_filter = st.multiselect("🌪️ Filtrar por Género (Opcional)", all_genres)
            
            # Apply Filter
            if selected_genres_filter:
                # Filter logic: Movie must contain AT LEAST one of the selected genres
                # We use regex to be robust
                pattern = '|'.join(selected_genres_filter)
                df_filtered = df_movies[df_movies['genres'].astype(str).str.contains(pattern, case=False, na=False)]
            else:
                df_filtered = df_movies
            
            with filter_cols[1]:
                st.caption(f"Mostrando {len(df_filtered)} películas de {len(df_movies)}")

            # Use fixed seed for consistent sampling across reruns
            np.random.seed(42) 
            # Sample from the FILTERED set
            if len(df_filtered) > 2000:
                subset_idx_vals = np.random.choice(df_filtered.index, 2000, replace=False)
                df_subset = df_movies.loc[subset_idx_vals].copy()
            else:
                df_subset = df_filtered.copy()
            
            # Re-map index to use 0...N for the subset logic downstream
            # Note: We need to be careful. The cluster_data['umap_coords'] corresponds to the ORIGINAL indices (0..6350).
            # So we must use the original dataframe indices to look up coordinates.
            subset_indices = df_subset.index.to_numpy() # These are the integer indices in the original dataframe
            
            # --- Search Control ---
            # Filter available titles to only those in the subset
            available_titles = sorted(df_subset["title"].unique())
            
            # Determine current selection index for dropdown
            current_idx = 0
            if st.session_state.selected_movie_title in available_titles:
                current_idx = available_titles.index(st.session_state.selected_movie_title)
            
            # Layout for controls
            c1, c2 = st.columns([3, 1])
            with c1:
                selected_from_dropdown = st.selectbox(
                    "🔍 Buscar película en el visualizador:",
                    options=[None] + available_titles,
                    index=current_idx + 1 if st.session_state.selected_movie_title in available_titles else 0,
                    format_func=lambda x: "Selecciona una película..." if x is None else x,
                    key="start_movie_selector"
                )
            
            # Handle dropdown change
            if selected_from_dropdown != st.session_state.selected_movie_title:
                st.session_state.selected_movie_title = selected_from_dropdown
                st.rerun()
            
            # --- Visualizations ---
            cols = st.columns(len(selected_to_compare))
            
            for idx, strategy_key in enumerate(selected_to_compare):
                with cols[idx]:
                    st.subheader(EMBEDDING_STRATEGIES[strategy_key]['name'])
                    
                    cluster_data = get_cluster_data_for_strategy(strategy_key)
                    
                    if cluster_data["has_umap"]:
                        # Prepare viz data specifically for this strategy
                        # We leverage the subset_indices which correspond to the ORIGINAL dataframe row numbers
                        # to fetch the correct UMAP coordinates and Labels for those specific movies.
                        
                        viz_df = pd.DataFrame({
                            "x": cluster_data['umap_coords'][subset_indices, 0],
                            "y": cluster_data['umap_coords'][subset_indices, 1],
                            "cluster": cluster_data['labels'][subset_indices].astype(str),
                            "title": df_subset["title"].values,
                            "genres": df_subset["genres"].values
                        })
                        
                        # Base chart
                        fig = px.scatter(
                            viz_df, 
                            x="x", y="y", 
                            color="cluster", 
                            hover_data=["title", "genres"],
                            height=500,
                            title=f"Mapa: {strategy_key}"
                        )
                        
                        # Highlight logic
                        if st.session_state.selected_movie_title:
                            # 1. Dim all points (optional, or just make selected huge)
                            fig.update_traces(marker=dict(opacity=0.3, size=5))
                            
                            # 2. Add specific trace for selected movie
                            highlight_row = viz_df[viz_df['title'] == st.session_state.selected_movie_title]
                            
                            if not highlight_row.empty:
                                fig.add_traces(
                                    px.scatter(highlight_row, x='x', y='y').update_traces(
                                        marker=dict(size=20, color='red', symbol='star', line=dict(width=2, color='white')),
                                        showlegend=False,
                                        hoverinfo='skip'
                                    ).data
                                )
                        else:
                            fig.update_traces(marker=dict(opacity=0.7, size=6))

                        fig.update_layout(showlegend=False, xaxis_visible=False, yaxis_visible=False, margin=dict(l=0,r=0,t=30,b=0))
                        
                        # Render with selection enabled
                        # key must be unique per chart
                        event = st.plotly_chart(fig, use_container_width=True, on_select="rerun", key=f"viz_{strategy_key}")
                        
                        # Handle selection event
                        if event and event["selection"]["points"]:
                            # Get the index of the selected point in the dataframe
                            point_index = event["selection"]["points"][0]["point_index"]
                            selected_movie = viz_df.iloc[point_index]["title"]
                            
                            # Update state and rerun if changed
                            if selected_movie != st.session_state.selected_movie_title:
                                st.session_state.selected_movie_title = selected_movie
                                st.rerun()
                                
                    else:
                        st.info("Clusters/UMAP no generados")
                        st.code(f"python scripts/08_generate_clusters.py --strategy {strategy_key} --compute_umap")


# ============== TAB 5: CREADOR (NUEVO) ==============
with tab5:
    st.header("🛠️ Creador de Estrategias")
    st.markdown("Diseña tu propia estrategia de recomendación seleccionando qué información debe usar la IA.")
    
    with st.form("create_strategy_form"):
        col1, col2 = st.columns(2)
        with col1:
            new_key = st.text_input("ID de Estrategia (sin espacios)", placeholder="ej: plot_actor_v2").lower().replace(" ", "_")
            new_name = st.text_input("Nombre Visible", placeholder="ej: Plot + Actor Focus")
        
        with col2:
            new_desc = st.text_area("Descripción", placeholder="Explicación breve...")
            
        st.subheader("Selecciona los campos para el Embedding")
        
        field_options = {
            "title": "Título de la película",
            "genres": "Géneros (Action, Drama...)",
            "plot outline": "Trama / Sinopsis",
            "director": "Director",
            "first_cast": "Actor Principal",
            "main_cast": "Elenco Principal (Lista)",
            "year": "Año de lanzamiento",
            "decade": "Década"
        }
        
        selected_fields = st.multiselect("Campos a incluir", list(field_options.keys()), default=["title", "genres"])
        
        # Live Preview of attributes
        st.write("---")
        st.caption("Vista previa de un registro (Template generado):")
        
        # Auto-generate template based on fields
        template_parts = []
        for f in selected_fields:
            if f == "title": template_parts.append("Title: {title}")
            elif f == "genres": template_parts.append("Genres: {genres}")
            elif f == "plot outline": template_parts.append("Plot: {plot outline}")
            elif f == "director": template_parts.append("Directed by {director}")
            elif f == "main_cast": template_parts.append("Starring {main_cast}")
            elif f == "year": template_parts.append("Year: {year}")
            else: template_parts.append(f"{f.capitalize()}: {{{f}}}")
            
        generated_template = ". ".join(template_parts)
        st.code(generated_template, language="text")
        
        submitted = st.form_submit_button("💾 Guardar Estrategia")
        
        if submitted:
            if not new_key or not new_name or not selected_fields:
                st.error("Faltan campos requeridos")
            else:
                payload = {
                    "key": new_key,
                    "name": new_name,
                    "description": new_desc,
                    "fields": selected_fields,
                    "template": generated_template
                }
                
                try:
                    res = requests.post(f"{API_BASE}/strategies/", json=payload)
                    if res.status_code == 200:
                        st.success(f"Estrategia '{new_name}' guardada correctamente!")
                        # Trigger reload
                        time.sleep(1)
                        st.experimental_rerun()
                    else:
                        st.error(f"Error: {res.text}")
                except Exception as e:
                    st.error(f"Error de conexión: {e}")

    # Section to Generate Embeddings for newly created strategies
    st.divider()
    st.subheader("⚡ Generador de Embeddings")
    
    # List strategies that exist but don't have embeddings file
    non_generated = [k for k in EMBEDDING_STRATEGIES.keys() if not get_strategy_status(k)]
    
    if non_generated:
        st.warning(f"Tienes {len(non_generated)} estrategias sin embeddings generados.")
        
        to_generate = st.selectbox("Selecciona estrategia para procesar", non_generated)
        
        if st.button(f"🚀 Generar Embeddings para '{to_generate}'"):
            with st.spinner("Iniciando proceso en segundo plano..."):
                try:
                    res = requests.post(f"{API_BASE}/strategies/{to_generate}/generate")
                    if res.status_code == 200:
                        st.success("✅ Tarea iniciada. Puede tardar unos minutos. Revisa la consola del servidor.")
                    else:
                        st.error(f"Error iniciando tarea: {res.text}")
                except Exception as e:
                    st.error(f"Error: {e}")
    else:
        st.success("Todas las estrategias tienen embeddings generados.")