import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import numpy as np

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

API_BASE = "http://localhost:8000/api/v1"

# Tabs
tab1, tab2 = st.tabs(["🔍 Búsqueda", "📊 Visualización"])

with tab1:
    st.header("⚙️ Configuración")
    limit = st.slider("Número de resultados", 1, 20, 5)
    
    # Health check
    try:
        health = requests.get(f"{API_BASE}/health").json()
        st.success(f"✅ API Online ({health['uptime_seconds']:.0f}s)")
    except:
        st.error("❌ API Offline")

# Búsqueda principal
query = st.text_input(
    "🔍 Describe la película que buscas",
    value="space alien thriller",
    placeholder="Ej: detective murder mystery small town"
)

if st.button("Buscar", type="primary") or query:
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
                            st.subheader(f"{i}. {movie['title']} ({movie['year']})")
                            st.markdown(f"**Géneros:** {movie['genres']}")
                            st.write(movie['plot_outline'])
                        
                        with col2:
                            score_pct = movie['score'] * 100
                            st.metric("Match", f"{score_pct:.1f}%")
                        
                        st.divider()
                
                # Tabla con todos los resultados
                if st.checkbox("Ver tabla completa"):
                    df = pd.DataFrame(data['results'])
                    df['score'] = (df['score'] * 100).round(2)
                    st.dataframe(df, use_container_width=True)
                    
            except Exception as e:
                st.error(f"Error: {e}")
    else:
        st.warning("La búsqueda debe tener al menos 10 caracteres")

with tab2:
    st.header("📊 Visualización de Vecindario")
    
    movie_idx = st.number_input("Índice de película", min_value=0, max_value=6350, value=0)
    n_neighbors = st.slider("Número de vecinos", 5, 50, 20)
    
    if st.button("Visualizar"):
        with st.spinner("Generando visualización..."):
            response = requests.get(
                f"{API_BASE}/recommendations/visualize/neighbors/{movie_idx}",
                params={"n_neighbors": n_neighbors}
            )
            data = response.json()
            
            df_viz = pd.DataFrame(data["movies"])
            
            fig = px.scatter(
                df_viz,
                x="x",
                y="y",
                color="is_target",
                hover_data=["title", "year", "genres"],
                title=f"Vecindario de: {data['target_movie']}",
                labels={"is_target": "Película objetivo"},
                width=900,
                height=600
            )
            
            fig.update_traces(marker=dict(size=12))
            st.plotly_chart(fig, use_container_width=True)
