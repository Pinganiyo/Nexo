import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

st.title("🎬 Movie Recommender Dashboard")
st.markdown("Búsqueda semántica de películas con IA")

API_BASE = "http://localhost:8000/api/v1"

# Sidebar con configuración
with st.sidebar:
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
