# Embedding Generation Schema

## Overview

This document explains how movie embeddings are generated for the FilmRecomender system.

## Multi-Strategy Embedding System

The system supports **7 different embedding strategies**, each optimized for different use cases:

| Strategy | Fields Used | Best For | Silhouette Score* |
|----------|-------------|----------|-------------------|
| `full` | title, director, cast, genres, year, plot | Semantic search | ~0.015 |
| `genres_only` | genres | Genre-based clustering | ~0.31 ✅ |
| `plot_only` | plot | Story similarity | ~0.02 |
| `people` | director, cast | Auteur/actor style | ~0.05 |
| `metadata` | title, genres, year | Quick metadata | ~0.08 |
| `genres_decade` | genres, decade | Era-genre analysis | ~0.25 |
| `director_genres` | director, genres | Director style | ~0.10 |

*Silhouette scores are approximate with K=15-25 clusters

---

## Usage

### Generate embeddings for a specific strategy:
```bash
python scripts/09_generate_strategy_embeddings.py --strategy genres_only
```

### Generate clusters with a strategy:
```bash
python scripts/08_generate_clusters.py --strategy genres_only --n_clusters 15 --compute_umap
```

### List all available strategies:
```bash
python scripts/09_generate_strategy_embeddings.py --list
```

---

## Data Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        RAW DATA (movies-cinemagoer.csv)                     │
│                              34 columns total                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PREPROCESSING (preprocessor.py)                     │
│  Selected 26 columns + derived fields                                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           text_for_embedding                                │
│  Combines selected text fields into a single string for embedding           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    EMBEDDING MODEL (all-MiniLM-L6-v2)                       │
│  Sentence Transformer → 384-dimensional vector                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         VECTOR OUTPUT (movie_embeddings.npy)                │
│  Shape: (num_movies, 384) - L2 Normalized                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Fields Used in `text_for_embedding`

| Field       | Example                                      | Why Used                                              |
|-------------|----------------------------------------------|-------------------------------------------------------|
| **title**   | "The Matrix"                                 | Core identifier, captures franchise/series            |
| **director**| "Lana Wachowski, Lilly Wachowski"            | Director style influences themes/visuals              |
| **main_cast**| "Keanu Reeves, Laurence Fishburne, ..."     | Actors associated with certain genres/styles          |
| **genres**  | "Action, Sci-Fi"                             | Primary semantic category                             |
| **year**    | "1999"                                       | Era context (80s action vs modern)                    |
| **plot**    | "A computer hacker learns about..."          | Rich semantic content, themes, story elements         |

### Text Composition Formula

```python
text_for_embedding = f"{title} ({year}). Directed by {director}. Starring {main_cast}. Genres: {genres}. {plot}"
```

**Example Output:**
```
The Matrix (1999). Directed by Lana Wachowski, Lilly Wachowski. 
Starring Keanu Reeves, Laurence Fishburne, Carrie-Anne Moss. 
Genres: Action, Sci-Fi. A computer hacker learns from mysterious 
rebels about the true nature of his reality and his role in the 
war against its controllers.
```

---

## Fields NOT Used in Embedding (Available for Filtering)

| Field             | Type    | Use Case                        |
|-------------------|---------|---------------------------------|
| **rating**        | float   | Filter by minimum IMDB score    |
| **votes**         | int     | Filter by popularity            |
| **runtime_minutes**| int    | Filter by duration              |
| **countries**     | string  | Filter by country of origin     |
| **languages**     | string  | Filter by language              |
| **certificates**  | string  | Filter by age rating            |
| **cover_url**     | string  | Display movie poster            |
| **decade**        | string  | Filter by era (derived field)   |

---

## Why This Composition?

### ✅ Included Fields Rationale

1. **Plot (dominates embedding)** - Contains the richest semantic information about themes, story arcs, character dynamics. A user searching "movies about time travel" will match plot descriptions.

2. **Genres** - Explicit categorical signal. Helps cluster action movies together, dramas together, etc.

3. **Director** - Captures auteur style. Searching for "Tarantino-style movies" benefits from director info.

4. **Cast** - Actor associations. Keanu Reeves → action/sci-fi. Tom Hanks → drama/heartfelt stories.

5. **Title + Year** - Context anchoring. Helps distinguish remakes, sequels, and provides temporal context.

### ❌ Excluded Fields Rationale

1. **Rating/Votes** - Numerical values don't embed well semantically. "8.5 rating" has no meaning to the text model. Better used as post-search filters.

2. **Runtime** - "120 minutes" is not semantically meaningful. Use for filtering ("show me movies under 2 hours").

3. **Countries/Languages** - Better as filters than embedding features. "USA" doesn't help find similar movies.

4. **Certificates** - Age ratings are categorical filters, not semantic content.

---

## Embedding Model Details

| Property            | Value                          |
|---------------------|--------------------------------|
| **Model**           | `all-MiniLM-L6-v2`             |
| **Dimension**       | 384                            |
| **Max Tokens**      | 256                            |
| **Normalization**   | L2 (unit vectors)              |
| **Similarity**      | Cosine (via dot product)       |
| **Index**           | FAISS `IndexFlatIP`            |

---

## Vector Index Pipeline

```
Embeddings (384-dim)  →  FAISS IndexFlatIP  →  Similarity Search
        ↓                                              ↓
   Normalized                                    Dot Product
   (|v| = 1)                                   = Cosine Similarity
```

---

## Clustering Layer

```
Embeddings  →  KMeans (25 clusters)  →  Cluster Labels
     ↓                                        ↓
   UMAP                                  Centroids
(2D projection)                      (cluster centers)
     ↓
Visualization
```

| Metric          | Value                |
|-----------------|----------------------|
| **Clusters**    | 25                   |
| **Algorithm**   | MiniBatchKMeans      |
| **Silhouette**  | ~0.015 (overlapping) |
| **UMAP dims**   | 2                    |
