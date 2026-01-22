import axios from 'axios';
import { supabase } from '../lib/supabase';

const API_BASE = `http://${window.location.hostname}:8000/api/v1`;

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
  full_cover_url?: string;
  poster_url?: string;
  imdb_id?: number;
  kind?: string;
}

export interface SearchResponse {
  query: string;
  results: Movie[];
  total_found: number;
}

// Helper to map Supabase snake_case results to our Camel/Interface shape
// Helper to map Supabase snake_case results to our Camel/Interface shape
const mapSupabaseToMovie = (item: any): Movie => {
  // Determine score: Similarity (0-1) > Rating (0-10) > Score column
  let finalScore = 0;
  if (item.similarity !== undefined) {
    finalScore = item.similarity;
  } else if (item.rating !== undefined) {
    finalScore = item.rating / 10.0; // Normalize 0-10 to 0-1
  } else if (item.score !== undefined) {
    // Score might be 0-10 or 0-1 depending on legacy
    finalScore = item.score > 1 ? item.score / 10.0 : item.score;
  }

  return {
    id: item.id,
    title: item.title,
    year: item.year,
    genres: item.genres || "Unknown",
    score: finalScore,
    plot_outline: item.plot_outline || "",
    cover_url: item.cover_url,
    full_cover_url: item.full_cover_url,
    poster_url: item.cover_url,
    imdb_id: item.imdb_id,
    kind: item.kind
  };
};

// SEMANTIC SEARCH: Keep using the Python API (Needs text-to-vector)
export const searchMovies = async (query: string, limit: number = 20, external: boolean) => {
  try {
    const response = await api.get<SearchResponse>('/recommendations/search', {
      params: {
        q: query,
        strategy: "optimized",
        limit: limit,
        quality_weight: 0.35,
        external: external
      }
    });
    return response.data;
  } catch (error) {
    console.warn("API Search failed, Python API might be down.", error);
    return { query, results: [], total_found: 0 };
  }
};

// GENRE SEARCH: Use Supabase Direct (No Python API needed)
export const getMoviesByGenre = async (genre: string, limit: number = 20) => {
  try {
    const { data, error } = await supabase
      .from('movies')
      .select('*')
      .ilike('genres', `%${genre}%`) // Case insensitive fuzzy match
      .not('cover_url', 'is', null) // Ensure images
      .not('score', 'is', null) // Ensure score exists
      .neq('score', 0) // Ensure score is not 0
      .order('score', { ascending: false }) // Sort by score
      .limit(limit);

    if (error) throw error;

    const results = (data || []).map(mapSupabaseToMovie);
    return {
      query: genre,
      results: results,
      total_found: results.length
    };
  } catch (err) {
    console.error("Supabase Genre Search Error:", err);
    return { query: genre, results: [], total_found: 0 };
  }
};


// RECOMMENDATIONS: Use Supabase Direct (No Python API needed)
export const getSimilarMovies = async (movieIndex: number) => {
  try {
    // 1. Get embedding for the target movie
    const { data: movieData, error: movieError } = await supabase
      .from('movies')
      .select('embedding')
      .eq('id', movieIndex)
      .single();

    if (movieError || !movieData) throw movieError || new Error("Movie not found");

    // 2. Call RPC 'match_movies'
    // Note: match_movies(query_embedding vector, match_threshold float, match_count int)
    const { data: similarMovies, error: rpcError } = await supabase.rpc('match_movies', {
      query_embedding: movieData.embedding,
      match_threshold: 0.1,
      match_count: 6 // Fetch one extra to skip self
    });

    if (rpcError) throw rpcError;

    // Filter out the movie itself and map
    return (similarMovies || [])
      .filter((m: any) => m.id !== movieIndex)
      .slice(0, 5)
      .map(mapSupabaseToMovie);

  } catch (err) {
    console.error("Supabase Recommendation Error:", err);
    return [];
  }
}

export const getSimilarByImdbId = async (imdbId: string | number) => {
  try {
    const cleanId = String(imdbId).replace('tt', '');

    // Call Python Backend which handles both DB lookup AND scraping
    const response = await api.get<SearchResponse>(`/recommendations/by-imdb/tt${cleanId}`, {
      params: {
        top_k: 5
      }
    });

    return response.data;
  } catch (err) {
    console.error("Error in getSimilarByImdbId:", err);
    return { query: String(imdbId), results: [], total_found: 0 };
  }
}

// BLOCKBUSTERS: Fetch directly from Supabase (Removes API requirement for Home page)
export const getBlockbusters = async (limit: number = 20) => {
  try {
    // Ideally use a 'popularity' sort. For now, we fetch a reliable batch with covers.
    const { data, error } = await supabase
      .from('movies')
      .select('*')
      .not('cover_url', 'is', null)
      .not('score', 'is', null)
      .neq('score', 0)
      .order('score', { ascending: false }) // Sort by score
      .limit(limit);

    if (error) throw error;

    const results = (data || []).map(mapSupabaseToMovie);

    return {
      query: "Trending",
      results: results,
      total_found: results.length
    };
  } catch (err) {
    console.error("Supabase Blockbuster Error:", err);
    // Fail gracefully
    return { query: "Error", results: [], total_found: 0 };
  }
};

export const getUserRecommendations = async (userId: string, limit: number = 5) => {
  try {
    const response = await api.get<SearchResponse>(`/recommendations/user/${userId}`, {
      params: { top_k: limit }
    });
    return response.data;
  } catch (err) {
    console.error("User Recs Error:", err);
    return { query: "Error", results: [], total_found: 0 };
  }
}

export const getUserDiscovery = async (userId: string) => {
  try {
    const response = await api.get(`/recommendations/user/${userId}/discovery`);
    return response.data;
  } catch (err) {
    console.error("User Discovery Error:", err);
    return null;
  }
}
