import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from umap import UMAP
from sklearn.manifold import TSNE
from src.config.settings import MOVIES_PARQUET, EMBEDDINGS_FILE

def visualize_embeddings(method='umap', n_samples=1000, save_html=True):
    """
    Visualiza embeddings en 2D usando UMAP o t-SNE
    
    Args:
        method: 'umap' o 'tsne'
        n_samples: Número de películas a visualizar (más rápido con menos)
        save_html: Si guarda el gráfico interactivo
    """
    print(f"📊 Visualizando embeddings con {method.upper()}")
    
    # Cargar datos
    df = pd.read_parquet(MOVIES_PARQUET)
    embeddings = np.load(EMBEDDINGS_FILE)
    
    # Tomar muestra aleatoria (para velocidad)
    if n_samples < len(df):
        indices = np.random.choice(len(df), n_samples, replace=False)
        df_sample = df.iloc[indices].reset_index(drop=True)
        embeddings_sample = embeddings[indices]
    else:
        df_sample = df
        embeddings_sample = embeddings
    
    print(f"   Muestras: {len(df_sample)}")
    print(f"   Dimensión original: {embeddings_sample.shape[1]}")
    
    # Reducción dimensional
    if method == 'umap':
        print("🔄 Ejecutando UMAP (puede tardar 1-2 min)...")
        reducer = UMAP(
            n_components=2,
            n_neighbors=15,
            min_dist=0.1,
            metric='cosine',
            random_state=42
        )
    else:  # tsne
        print("🔄 Ejecutando t-SNE (puede tardar 2-3 min)...")
        reducer = TSNE(
            n_components=2,
            perplexity=30,
            n_iter=1000,
            random_state=42
        )
    
    embeddings_2d = reducer.fit_transform(embeddings_sample)
    
    # Añadir coordenadas al DataFrame
    df_sample['x'] = embeddings_2d[:, 0]
    df_sample['y'] = embeddings_2d[:, 1]
    
    # Extraer género principal para colorear
    df_sample['main_genre'] = df_sample['genres'].str.split(',').str[0].fillna('Unknown')
    
    # Truncar plot para hover
    df_sample['plot_short'] = df_sample['plot outline'].str[:100] + '...'
    
    print("✅ Reducción completada")
    print(f"   Dimensión reducida: 2D")
    
    # Crear visualización interactiva con Plotly
    fig = px.scatter(
        df_sample,
        x='x',
        y='y',
        color='main_genre',
        hover_data={
            'title': True,
            'year': True,
            'genres': True,
            'plot_short': True,
            'x': False,
            'y': False,
            'main_genre': False
        },
        title=f'Mapa de Películas - {method.upper()} (2D)',
        labels={'main_genre': 'Género Principal'},
        width=1200,
        height=800
    )
    
    # Mejorar estilo
    fig.update_traces(marker=dict(size=8, opacity=0.7))
    fig.update_layout(
        template='plotly_dark',
        hovermode='closest',
        font=dict(size=12)
    )
    
    # Guardar HTML interactivo
    if save_html:
        output_file = project_root / f'data/processed/embeddings_viz_{method}.html'
        fig.write_html(str(output_file))
        print(f"💾 Visualización guardada en: {output_file}")
        print(f"   Abre el archivo HTML en tu navegador para explorar")
    
    # Mostrar en navegador (opcional)
    fig.show()
    
    return df_sample, embeddings_2d


def visualize_specific_movies(movie_titles: list, context_size=500):
    """
    Visualiza películas específicas en contexto con sus vecinas
    
    Args:
        movie_titles: Lista de títulos de películas a destacar
        context_size: Cuántas películas mostrar alrededor
    """
    df = pd.read_parquet(MOVIES_PARQUET)
    embeddings = np.load(EMBEDDINGS_FILE)
    
    # Encontrar índices de películas buscadas
    target_indices = []
    for title in movie_titles:
        matches = df[df['title'].str.contains(title, case=False, na=False)]
        if not matches.empty:
            target_indices.append(matches.index[0])
            print(f"✓ Encontrada: {matches.iloc[0]['title']} (índice {matches.index[0]})")
    
    if not target_indices:
        print("❌ No se encontraron películas con esos títulos")
        return
    
    # Tomar muestra + películas objetivo
    sample_indices = np.random.choice(len(df), context_size, replace=False)
    all_indices = np.unique(np.concatenate([sample_indices, target_indices]))
    
    df_viz = df.iloc[all_indices].copy()
    embeddings_viz = embeddings[all_indices]
    
    # Reducir dimensionalidad
    print("🔄 Reduciendo dimensionalidad...")
    reducer = UMAP(n_components=2, n_neighbors=15, min_dist=0.1, metric='cosine', random_state=42)
    coords_2d = reducer.fit_transform(embeddings_viz)
    
    df_viz['x'] = coords_2d[:, 0]
    df_viz['y'] = coords_2d[:, 1]
    
    # Marcar películas objetivo
    df_viz['is_target'] = df_viz.index.isin(target_indices)
    df_viz['marker_size'] = df_viz['is_target'].map({True: 15, False: 6})
    df_viz['plot_short'] = df_viz['plot outline'].str[:100] + '...'
    
    # Visualizar
    fig = go.Figure()
    
    # Películas de contexto
    context = df_viz[~df_viz['is_target']]
    fig.add_trace(go.Scatter(
        x=context['x'],
        y=context['y'],
        mode='markers',
        marker=dict(size=6, opacity=0.4, color='lightgray'),
        text=context['title'],
        hovertemplate='<b>%{text}</b><br>Año: %{customdata[0]}<br>Géneros: %{customdata[1]}<extra></extra>',
        customdata=context[['year', 'genres']].values,
        name='Otras películas'
    ))
    
    # Películas objetivo (destacadas)
    targets = df_viz[df_viz['is_target']]
    fig.add_trace(go.Scatter(
        x=targets['x'],
        y=targets['y'],
        mode='markers+text',
        marker=dict(size=15, color='red', symbol='star'),
        text=targets['title'],
        textposition='top center',
        hovertemplate='<b>%{text}</b><br>Año: %{customdata[0]}<br>Géneros: %{customdata[1]}<br>%{customdata[2]}<extra></extra>',
        customdata=targets[['year', 'genres', 'plot_short']].values,
        name='Películas objetivo'
    ))
    
    fig.update_layout(
        title='Películas en Espacio Vectorial (Películas objetivo destacadas)',
        template='plotly_dark',
        width=1200,
        height=800,
        showlegend=True
    )
    
    output_file = project_root / 'data/processed/specific_movies_viz.html'
    fig.write_html(str(output_file))
    print(f"💾 Guardado en: {output_file}")
    
    fig.show()
    return df_viz


if __name__ == "__main__":
    print("=" * 60)
    print("VISUALIZACIÓN DE EMBEDDINGS")
    print("=" * 60)
    
    # Opción 1: Visualización general con UMAP
    print("\n1️⃣ Mapa general de películas")
    df_viz, coords = visualize_embeddings(method='umap', n_samples=1000)
    
    # Opción 2: Visualizar películas específicas
    print("\n" + "=" * 60)
    print("2️⃣ Visualización de películas específicas")
    visualize_specific_movies(
        movie_titles=['Alien', 'Star Wars', 'Blade Runner', 'The Matrix'],
        context_size=500
    )
