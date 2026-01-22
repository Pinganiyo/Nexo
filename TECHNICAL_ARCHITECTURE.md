
# Nexo Technical Architecture & Contextualization

## 1. Project Overview
Nexo is a modern, personalized movie recommendation platform that leverages state-of-the-art AI to move beyond simple genre matching. It understands "what a movie is about" by analyzing its plot, tone, and themes using high-dimensional vector embeddings.

## 2. Artificial Intelligence Engine

### The Embedding Model
Nexo uses **`all-mpnet-base-v2`** (a Sentence-BERT model) to power its understanding of content.
-   **Why this model?** It is currently one of the highest-performing models for semantic search, capable of capturing deep contextual meaning from text.
-   **Process**: Every movie's plot outline is fed into this model, which converts the text into a **768-dimensional vector** (a list of 768 numbers).
-   **Result**: Movies with similar themes, even if they share no keywords (e.g., "Interstellar" and "The Martian" both involve isolation in space), will have vectors that are mathematically close to each other having a high cosine similarity.

### Semantic recommendations
Unlike traditional search engines that look for exact word matches (keyword matching), Nexo uses **Semantic Search**.
-   When a user watches a movie, we calculate the "average vectors" of their watch history.
-   This creates a "User Profile Vector" that represents their unique taste in mathematical space.
-   We then search the database for movies whose vectors are closest to this User Profile Vector.

---

## 3. Recommendation Logic & Weighted Scoring

Finding similar movies is only half the battle. A recommendation engine must also account for **quality**. A movie might be thematically perfect but critically panned.

### The Hybrid Weighted Formula
Nexo implements a weighted scoring algorithm to balance **Relevance** (Similarity) vs. **Quality** (Rating).

The formula used in the backend is:
```python
Final Score = (Similarity × (1 - W)) + (Normalized Rating × W)
```
*Where `W` is the Quality Weight (e.g., 0.35).*

**Example:**
-   **Similarity**: 90% (0.90) - The movie is a perfect match for your taste.
-   **Rating**: 8/10 (0.80) - It's a good movie.
-   **Weight**: 0.35 (35% importance given to quality).

```
Score = (0.90 × 0.65) + (0.80 × 0.35)
Score = 0.585 + 0.280
Final Score = 0.865 (86.5% Match)
```

This ensures that a slightly less relevant but masterpiece-level film might rank higher than a highly relevant but terrible movie.

---

## 4. Vector Search & Scaling

### The scaling Problem
In a traditional system, finding the "closest" match requires comparing the user's vector against *every single movie* in the database (O(n) complexity). With millions of items, this becomes too slow.

### The Solution: Vector Database (pgvector)
Nexo uses **Supabase (PostgreSQL)** equipped with the **`pgvector`** extension.
-   **Storage**: Usage of a specialized `vector` data type column to store embeddings directly in the SQL table.
-   **Indexing**: It utilizes HNSW (Hierarchical Navigable Small World) or IVFFlat indexing to perform Approximate Nearest Neighbor (ANN) search.
-   **Performance**: This allows the database to find the top 5 matches out of thousands of records in milliseconds, without scanning the entire dataset.

---

## 5. Data Engineering Pipeline

### Data Source
The dataset is derived from the **IMDb (Cinemagoer)** library, extracting:
-   Metadata: Title, Year, Genres, Ratings.
-   Context: Plot Outlines, Summaries.
-   Visuals: High-quality cover URLs.

### ETL Process (Extract, Transform, Load)
1.  **Cleaning**: Raw data often contains noise (e.g., obscure TV episodes, formatting errors). A Python pipeline (`clean_bad_movies.py`) filters these out.
2.  **Vectorization**: A batch processing script iterates through the clean data, generates embeddings using the AI model, and attaches them to the records.
3.  **Ingestion**: The structured data is upserted into Supabase, ensuring atomic consistency.

---

## 6. How Recommendations are Made (End-to-End Flow)

1.  **Interaction**: User clicks "Play" on a movie.
2.  **Logging**: The app logs this interaction in the `watch_history` table.
3.  **Profile Generation**:
    -   The system fetches the user's last `N` watched movies.
    -   It converts their IDs to their respective vectors.
    -   It computes the **Centroid** (mathematical average) of these vectors to determine the user's current "vibe".
4.  **Retrieval**:
    -   The User Centroid is sent to Supabase.
    -   `pgvector` finds the nearest neighbors (candidate generation).
5.  **Filtering & Ranking**:
    -   Movies already watched are removed (Bloom Filter or Set exclusion).
    -   Candidates are re-scored using the **Weighted Formula** (Quality check).
6.  **Presentation**: The top results are sent to the frontend `PersonalRecs` component.
