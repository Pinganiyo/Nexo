# School Memory Project: FilmRecommender

## 1. Introduction
**FilmRecommender** is an advanced movie recommendation system that leverages Artificial Intelligence and Natural Language Processing (NLP) to understand the *semantic meaning* of user queries. Unlike traditional keyword-based search engines, this project allows users to describe what they want to watch in natural language (e.g., "a sci-fi movie about time travel with a mind-bending plot") and receive accurate recommendations.

## 2. Why this Project?
The primary goal of this project is to solve the "choice paralysis" problem in streaming platforms. Standard recommendation systems often rely on collaborative filtering (what others liked) or simple metadata matching (genres, actors). 

**FilmRecommender** aims to:
- Provide **semantic search capabilities**: Understanding the *context* of a query.
- Balance **relevance and quality**: Using a hybrid scoring system that considers both how well a movie matches the description and its overall critical acclaim.
- Explore **modern AI technologies**: Implementing vector databases and transformer models in a real-world application.

## 3. Technical Architecture (Structure)
The project is structured into three main components: a Python backend for data processing and inference, a React frontend for the user interface, and an interactive dashboard for analytics.

### Directory Structure
- **`src/` (Backend Logic)**: Contains the core Python code.
    - `api/`: FastAPI endpoints handling client requests.
    - `services/`: Business logic, including the recommendation engine (`recommender.py`).
    - `embeddings/`: Scripts for generating vector embeddings from text (`generator.py`).
    - `data/`: Data ingestion and preprocessing scripts.
- **`nexo/` (Frontend)**: A modern web application built with **React** and **Vite**.
    - `src/components/`: Reusable UI components (e.g., MovieCard).
    - `src/pages/`: Main views (Home, Search, Details).
- **`dashboard.py`**: An analytics dashboard built with **Streamlit** to visualize data distributions and test the recommendation engine internally.
- **`data/`**: Stores raw and processed datasets (Parquet files) and the FAISS vector index.

## 4. Technologies Used
### Backend (AI & Data)
- **Python**: Primary programming language.
- **SentenceTransformers**: Framework for state-of-the-art text and image embeddings.
- **FAISS (Facebook AI Similarity Search)**: Library for efficient similarity search of dense vectors.
- **Pandas**: For data manipulation and analysis.
- **FastAPI**: High-performance web framework for the API.

### Frontend
- **React**: JavaScript library for building user interfaces.
- **Vite**: Next-generation frontend tooling.
- **TypeScript**: For type-safe code.
- **CSS Modules**: For modular and scoped styling.

### Tools & Infrastructure
- **HuggingFace Datasets**: Source of the movie data.
- **Streamlit**: For rapid prototyping of the data dashboard.

## 5. Model Used
The core of the intelligence system is a **Transformer-based Language Model**.

- **Model Name**: `all-mpnet-base-v2`
- **Type**: Sentence Transformer (mapping sentences to a 768-dimensional dense vector space).
- **Reason for Choice**: This model offers the best quality for semantic search tasks, capturing subtle nuances in language better than smaller models like `all-MiniLM-L6-v2`, even if it is slightly more computationally expensive.

## 6. How Data is "Trained" (Processed)
Since the model is *pre-trained* on massive amounts of text data, we don't "train" it from scratch. Instead, we perform an **Indexing Process**:

1.  **Data Ingestion**: The system downloads the `timashan/movies-cinemagoer` dataset from HuggingFace.
2.  **Preprocessing**: Data is cleaned (normalizing ratings, fixing text issues).
3.  **Embedding Generation**:
    - For each movie, a "rich text representation" is created by combining its Title, Plot, Genres, Director, and Cast.
    - The `all-mpnet-base-v2` model processes this text and outputs a vector (embedding) of 768 numbers representing the movie's semantic meaning.
    - This process is handled by `src/embeddings/generator.py`.
4.  **Indexing**: These vectors are stored in a **FAISS Index**. This allows the system to compare millions of vectors in milliseconds to find the closest matches.

## 7. How it Works (Functionality)
The user journey follows this flow:

1.  **User Input**: The user types a query into the React frontend (e.g., "inspiring sports movies").
2.  **Vectorization**: The backend receives the text and uses the same `all-mpnet-base-v2` model to convert the query into a vector.
3.  **Similarity Search**: The system asks the FAISS index: *"Which movie vectors are mathematically closest to this query vector?"*
4.  **Hybrid Ranking**:
    - The system retrieves the top candidates based on semantic similarity.
    - It then applies a **Hybrid Score** formula:
      `Final Score = (Similarity * 0.7) + (Quality Score * 0.3)`
    - *Quality Score* is derived from the movie's rating and vote count, ensuring that users see popular, high-quality films that *also* match their request.
5.  **Display**: The sorted results are sent back to the frontend and displayed as interactive movie cards.

## 8. Conclusion
**FilmRecommender** successfully demonstrates how modern AI can enhance user experience. By moving beyond keyword matching to semantic understanding, it provides a more intuitive and effective way to discover content. The project combines robust backend engineering with a sleek modern frontend, creating a comprehensive full-stack AI application.
