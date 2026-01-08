"""
Endpoints for exporting data to Power BI and other BI tools
"""
from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from typing import Optional
import pandas as pd
import io
import json
from pathlib import Path

from src.services.clustering import get_clusterer
from src.api.dependencies import get_recommender

router = APIRouter(prefix="/export", tags=["Export/BI"])


@router.get("/movies/csv")
def export_movies_csv(
    limit: Optional[int] = Query(None, description="Limit number of rows (None = all)"),
    include_clusters: bool = Query(True, description="Include cluster assignments")
):
    """
    Export movies data as CSV for Power BI
    
    **Usage in Power BI:**
    1. Get Data → Web
    2. URL: http://localhost:8000/api/v1/export/movies/csv
    3. Load and transform
    """
    recommender = get_recommender()
    df = recommender.df.copy()
    
    if include_clusters:
        try:
            clusterer = get_clusterer()
            if clusterer._is_fitted:
                df['cluster_id'] = clusterer.labels
        except:
            pass
    
    if limit:
        df = df.head(limit)
    
    # Select columns relevant for BI
    columns_to_export = [
        'title', 'year', 'genres', 'director', 'rating', 'votes',
        'countries', 'languages', 'runtimes', 'plot outline'
    ]
    
    # Add cluster if available
    if 'cluster_id' in df.columns:
        columns_to_export.append('cluster_id')
    
    # Filter to existing columns
    columns_to_export = [c for c in columns_to_export if c in df.columns]
    df_export = df[columns_to_export]
    
    # Create CSV in memory
    stream = io.StringIO()
    df_export.to_csv(stream, index=True, index_label='movie_index')
    stream.seek(0)
    
    return StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=movies_export.csv"}
    )


@router.get("/clusters/summary")
def export_clusters_summary():
    """
    Export cluster summary statistics for Power BI dashboards
    
    Returns a flat JSON structure optimized for Power BI tables
    """
    clusterer = get_clusterer()
    
    if not clusterer._is_fitted:
        return {"error": "Clustering not available"}
    
    stats = clusterer.get_cluster_stats()
    
    # Flatten for Power BI
    flat_data = []
    for s in stats:
        row = {
            "cluster_id": s["cluster_id"],
            "movie_count": s["movie_count"],
            "dominant_genre": s["dominant_genre"],
            "avg_year": s.get("avg_year"),
            "year_min": s["year_range"].get("min"),
            "year_max": s["year_range"].get("max"),
        }
        # Add top 3 genres as separate columns
        for i, genre in enumerate(s.get("top_genres", [])[:3]):
            row[f"genre_{i+1}"] = genre.get("genre", "")
            row[f"genre_{i+1}_pct"] = genre.get("percentage", 0)
        
        flat_data.append(row)
    
    return {
        "n_clusters": clusterer.n_clusters,
        "total_movies": len(clusterer.df),
        "clusters": flat_data
    }


@router.get("/genres/distribution")
def export_genres_distribution():
    """
    Export genre distribution data for Power BI pie/bar charts
    """
    recommender = get_recommender()
    df = recommender.df
    
    # Parse genres and count
    genre_counts = {}
    for genres_str in df['genres'].dropna():
        for genre in str(genres_str).split(', '):
            genre = genre.strip()
            if genre:
                genre_counts[genre] = genre_counts.get(genre, 0) + 1
    
    # Sort by count
    sorted_genres = sorted(genre_counts.items(), key=lambda x: x[1], reverse=True)
    
    return {
        "total_movies": len(df),
        "genres": [{"genre": g, "count": c, "percentage": round(c/len(df)*100, 2)} 
                   for g, c in sorted_genres]
    }


@router.get("/years/distribution")
def export_years_distribution():
    """
    Export year distribution data for Power BI time series
    """
    recommender = get_recommender()
    df = recommender.df
    
    # Count movies per year
    year_counts = df['year'].dropna().astype(int).value_counts().sort_index()
    
    # Also by decade
    df_clean = df[df['year'].notna()].copy()
    df_clean['decade'] = (df_clean['year'] // 10 * 10).astype(int)
    decade_counts = df_clean['decade'].value_counts().sort_index()
    
    return {
        "by_year": [{"year": int(y), "count": int(c)} for y, c in year_counts.items()],
        "by_decade": [{"decade": int(d), "count": int(c)} for d, c in decade_counts.items()]
    }


@router.get("/ratings/distribution")
def export_ratings_distribution():
    """
    Export rating distribution for Power BI histograms
    """
    recommender = get_recommender()
    df = recommender.df
    
    # Rating bins
    ratings = df['rating'].dropna()
    
    bins = [0, 2, 4, 5, 6, 7, 8, 9, 10]
    labels = ['0-2', '2-4', '4-5', '5-6', '6-7', '7-8', '8-9', '9-10']
    
    binned = pd.cut(ratings, bins=bins, labels=labels, right=False)
    distribution = binned.value_counts().sort_index()
    
    return {
        "stats": {
            "mean": round(ratings.mean(), 2),
            "median": round(ratings.median(), 2),
            "std": round(ratings.std(), 2),
            "min": round(ratings.min(), 2),
            "max": round(ratings.max(), 2)
        },
        "distribution": [{"range": str(r), "count": int(c)} for r, c in distribution.items()]
    }


@router.get("/powerbi/odata")
def export_odata_feed(
    table: str = Query("movies", description="Table: movies, clusters, genres, years"),
    top: int = Query(1000, description="Number of records"),
    skip: int = Query(0, description="Records to skip (pagination)")
):
    """
    OData-style endpoint for Power BI DirectQuery
    
    **Power BI Connection:**
    1. Get Data → OData Feed
    2. URL: http://localhost:8000/api/v1/export/powerbi/odata?table=movies
    """
    recommender = get_recommender()
    df = recommender.df.copy()
    
    if table == "movies":
        # Select columns and paginate
        columns = ['title', 'year', 'genres', 'director', 'rating', 'votes', 
                   'countries', 'languages', 'runtimes']
        columns = [c for c in columns if c in df.columns]
        result = df[columns].iloc[skip:skip+top]
        result = result.reset_index()
        result = result.rename(columns={'index': 'movie_id'})
        
        return {
            "@odata.count": len(df),
            "value": result.fillna("").to_dict(orient='records')
        }
    
    elif table == "clusters":
        try:
            clusterer = get_clusterer()
            stats = clusterer.get_cluster_stats()
            return {
                "@odata.count": len(stats),
                "value": stats[skip:skip+top]
            }
        except:
            return {"error": "Clusters not available"}
    
    elif table == "genres":
        result = export_genres_distribution()
        return {
            "@odata.count": len(result["genres"]),
            "value": result["genres"][skip:skip+top]
        }
    
    elif table == "years":
        result = export_years_distribution()
        return {
            "@odata.count": len(result["by_year"]),
            "value": result["by_year"][skip:skip+top]
        }
    
    return {"error": f"Unknown table: {table}"}
