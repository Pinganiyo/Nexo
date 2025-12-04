import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import numpy as np
import pandas as pd
import plotly.express as px
from sklearn.decomposition import PCA
from src.config.settings import MOVIES_PARQUET, EMBEDDINGS_FILE

def analyze_principal_components(n_components=10):
    """Analiza las componentes principales de los embeddings"""
    
    df = pd.read_parquet(MOVIES_PARQUET)
    embeddings = np.load(EMBEDDINGS_FILE)
    
    print(f"🔍 Analizando {n_components} componentes principales...")
    
    # PCA
    pca = PCA(n_components=n_components)
    embeddings_pca = pca.fit_transform(embeddings)
    
    # Varianza explicada
    print("\n📊 Varianza explicada por componente:")
    for i, var in enumerate(pca.explained_variance_ratio_):
        print(f"   PC{i+1}: {var*100:.2f}%")
    
    print(f"\n✅ Total varianza (top {n_components}): {pca.explained_variance_ratio_.sum()*100:.2f}%")
    
    # Añadir componentes al DataFrame
    for i in range(n_components):
        df[f'PC{i+1}'] = embeddings_pca[:, i]
    
    # Visualizar películas en PC1 vs PC2 (las 2 dimensiones más importantes)
    df['main_genre'] = df['genres'].str.split(',').str[0].fillna('Unknown')
    
    fig = px.scatter(
        df.sample(min(2000, len(df))),  # Muestra para velocidad
        x='PC1',
        y='PC2',
        color='main_genre',
        hover_data=['title', 'year', 'genres'],
        title='Películas en Componentes Principales (PC1 vs PC2)',
        labels={'main_genre': 'Género Principal'},
        width=1200,
        height=800
    )
    
    fig.update_layout(template='plotly_white')
    output_file = project_root / 'data/processed/pca_analysis.html'
    fig.write_html(str(output_file))
    print(f"\n💾 Visualización PCA guardada en: {output_file}")
    
    # Top películas en cada extremo de PC1
    print("\n" + "=" * 60)
    print("🎬 Películas extremas en PC1 (componente principal):")
    print("\nTop 5 con PC1 más ALTO:")
    top_pc1 = df.nlargest(5, 'PC1')[['title', 'year', 'genres', 'PC1']]
    print(top_pc1.to_string(index=False))
    
    print("\nTop 5 con PC1 más BAJO:")
    bottom_pc1 = df.nsmallest(5, 'PC1')[['title', 'year', 'genres', 'PC1']]
    print(bottom_pc1.to_string(index=False))
    
    fig.show()
    return df, pca


if __name__ == "__main__":
    analyze_principal_components(n_components=10)
