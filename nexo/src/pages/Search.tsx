import { useState, useEffect } from 'react';
import { Search as SearchIcon, Loader2, X } from 'lucide-react';
import { getBlockbusters, searchMovies, Movie } from '../services/api'; // Added getBlockbusters
import { MovieCard } from '../components/MovieCard';
import './Search.css';

import { MovieDetails } from '../components/MovieDetails';

export const Search = () => {
    const [query, setQuery] = useState('');
    const [results, setResults] = useState<Movie[]>([]);
    const [defaultMovies, setDefaultMovies] = useState<Movie[]>([]); // Store default blockbusters
    const [loading, setLoading] = useState(false);
    const [selectedMovie, setSelectedMovie] = useState<Movie | null>(null);
    const [isDiscovery, setIsDiscovery] = useState(false);

    const [limit, setLimit] = useState(20);
    const [hasMore, setHasMore] = useState(true);

    // Load default blockbusters on mount
    useEffect(() => {
        const fetchDefaults = async () => {
            setLoading(true);
            try {
                const data = await getBlockbusters(20);
                setDefaultMovies(data.results);
                setResults(data.results); // Initialize results with blockbusters
            } catch (err) {
                console.error(err);
            } finally {
                setLoading(false);
            }
        };
        fetchDefaults();
    }, []);

    // Debounce search effect (reset limit on query change)
    useEffect(() => {
        const timeoutId = setTimeout(() => {
            setLimit(20); // Reset limit
            setHasMore(true);
            if (query.trim().length > 1) {
                performSearch(query, 20, isDiscovery);
            } else if (query.trim().length === 0) {
                setIsDiscovery(false);
                performDefaultFetch(20);
            }
        }, 500);

        return () => clearTimeout(timeoutId);
    }, [query]);

    // Handle Limit change (Load More)
    useEffect(() => {
        if (limit > 20) {
            if (query.trim().length > 1) {
                performSearch(query, limit, isDiscovery);
            } else {
                performDefaultFetch(limit);
            }
        }
    }, [limit]);

    const performSearch = async (q: string, l: number, external: boolean = false) => {
        if (l === 20) setLoading(true); // Only show main loader on initial search
        setIsDiscovery(external);
        try {
            const data = await searchMovies(q, l, external);
            // If we got back same or less then requested limit (and previous was less), we might be done
            // But since 'limit' is total requested, we just replace results.
            if (data.results.length < l) setHasMore(false);
            setResults(data.results);
        } catch (error) {
            console.error(error);
        } finally {
            setLoading(false);
        }
    };

    const performDefaultFetch = async (l: number) => {
        if (l === 20) setLoading(true);
        try {
            // If we already have defaults cached and limit is 20, use that to avoid flicker
            if (l === 20 && defaultMovies.length > 0 && query === '') {
                setResults(defaultMovies);
                setLoading(false);
                return;
            }

            const data = await getBlockbusters(l);
            setResults(data.results);
            if (l === 20) setDefaultMovies(data.results); // Cache initial 20
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    }

    // Intersection Observer for Infinite Scroll
    useEffect(() => {
        const observer = new IntersectionObserver(
            entries => {
                if (entries[0].isIntersecting && !loading && hasMore) {
                    setLimit(prev => prev + 20);
                }
            },
            { threshold: 1.0 }
        );

        const target = document.querySelector('#load-more-trigger');
        if (target) observer.observe(target);

        return () => observer.disconnect();
    }, [loading, hasMore, results]); // Re-attach when results change to ensure target exists


    return (
        <div className={`search-page container fade-in ${isDiscovery ? 'discovery-active' : ''}`}>
            <div className="search-bar-sticky">
                <div className="search-input-box">
                    <SearchIcon className="search-icon-input" size={24} />
                    <input
                        type="text"
                        placeholder="Titles, people, genres..."
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        className="search-input-clean"
                        autoFocus
                    />

                    <div className="search-actions">
                        {loading && <Loader2 className="animate-spin" size={20} color="#666" />}

                        {!loading && query.length > 2 && (
                            <button
                                className="wink-btn"
                                onClick={() => performSearch(query, 10, true)}
                                title="Discovery Mode: Search External and Show Missing"
                                style={{ marginRight: '8px', cursor: 'pointer', background: 'none', border: 'none', fontSize: '18px', color: '#888' }}
                            >
                                ;)
                            </button>
                        )}

                        {query && !loading && (
                            <button className="clear-btn" onClick={() => setQuery('')}>
                                <X size={20} />
                            </button>
                        )}
                    </div>
                </div>
            </div>

            <div className="search-results-area">
                {results.length > 0 && (
                    <div className="movies-grid">
                        {results.map((movie, idx) => (
                            <MovieCard key={idx} movie={movie} index={idx} onClick={setSelectedMovie} />
                        ))}
                    </div>
                )}

                {results.length === 0 && query.length > 0 && !loading && (
                    <div className="no-results-clean">
                        <p>No matches found for "{query}"</p>
                    </div>
                )}

                {results.length === 0 && query.length === 0 && (
                    <div className="search-empty-state">
                        <div className="empty-state-content">
                            <h3>Find your next favorite story.</h3>
                            <p>Search specifically on plot, characters, or mood.</p>
                        </div>
                    </div>
                )}

                {/* Infinite Scroll Trigger */}
                {results.length > 0 && hasMore && (
                    <div id="load-more-trigger" style={{ height: '20px', margin: '1rem 0' }}></div>
                )}
            </div>

            <MovieDetails movie={selectedMovie} onClose={() => setSelectedMovie(null)} />
        </div>
    );
};
