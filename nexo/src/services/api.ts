import axios from 'axios';

const API_BASE = "http://localhost:8000/api/v1";

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export interface Movie {
  id: number;
  title: string;
  year: number;
  genres: string;
  score: number;
  plot_outline: string;
  cover_url?: string;
  poster_url?: string;
  imdb_id?: number;
  kind?: string;
}

export interface SearchResponse {
  query: string;
  results: Movie[];
  total_found: number;
}

// Optimized Search using 'optimized' strategy
export const searchMovies = async (query: string, limit: number = 20) => {
  const response = await api.get<SearchResponse>('/recommendations/search', {
    params: { q: query, strategy: "optimized", limit: limit }
  });
  return response.data;
};

// Get Similar Movies by ID
export const getSimilarMovies = async (movieIndex: number) => {
  // Determine how many similar films to fetch. User requested 5.
  const response = await api.get<SearchResponse>(`/recommendations/by-movie/${movieIndex}`, {
    params: { top_k: 5 }
  });
  return response.data.results;
}

// "Blockbusters" - Simulated by searching for high profile terms or using specific logic
// Since the prompt asks to "just set the blockbuster movies" in "Home" (mohe),
// We will fetch a mix of action/adventure/popular movies.
export const getBlockbusters = async (limit: number = 20) => {
  // We can define a list of blockbuster-y queries to get a nice grid
  // For now, let's just make one broad query that yields popular results.
  // "Action Adventure Sci-Fi Blockbuster"
  const response = await api.get<SearchResponse>('/recommendations/search', {
    params: { q: "Action Adventure Sci-Fi Epic", strategy: "optimized", limit: limit }
  });
  return response.data;
};
