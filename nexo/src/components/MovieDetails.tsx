import { motion, AnimatePresence } from 'framer-motion';
import { X, Calendar, ImageOff, ArrowLeft, Play } from 'lucide-react';
import { Movie, getSimilarMovies } from "../services/api";
import { useState, useEffect, useRef } from 'react';
import { MovieCard } from './MovieCard';
import { useAuth } from '../context/AuthContext';
import { supabase } from '../lib/supabase';
import './MovieDetails.css';

import { getTranslation } from '../utils/i18n';

interface MovieDetailsProps {
    movie: Movie | null;
    onClose: () => void;
}

export const MovieDetails = ({ movie, onClose }: MovieDetailsProps) => {
    // Internal state for history navigation
    const [currentMovie, setCurrentMovie] = useState<Movie | null>(null);
    const [history, setHistory] = useState<Movie[]>([]);

    const [imgSrc, setImgSrc] = useState<string | undefined>(undefined);
    const [imgError, setImgError] = useState(false);
    const [similar, setSimilar] = useState<Movie[]>([]);
    const [isPlaying, setIsPlaying] = useState(false);

    // Auth & History
    const { user, profile } = useAuth();
    const t = getTranslation(profile?.nationality);
    const watchTimerRef = useRef<number | null>(null);
    const hasLoggedRef = useRef(false);

    // Reset state when the prop movie changes (new modal opening)
    useEffect(() => {
        if (movie) {
            setCurrentMovie(movie);
            setHistory([]);
            setIsPlaying(false);
        } else {
            setCurrentMovie(null);
            setHistory([]);
        }
    }, [movie]);

    // React to changes in currentMovie (internal navigation)
    useEffect(() => {
        let active = true;

        if (currentMovie) {
            // Prioritize HQ
            setImgSrc(currentMovie.full_cover_url || currentMovie.cover_url);
            setImgError(false);
            setSimilar([]); // Clear previous
            hasLoggedRef.current = false; // Reset log flag for new movie

            const fetchDetails = async () => {
                try {
                    // Check if it's an external movie (id = -1) or normal one
                    if (currentMovie.id === -1 && currentMovie.imdb_id) {
                        // External: Fetch details + similar
                        // Import dynamically to avoid circle if needed, or just assume imported
                        const { getSimilarByImdbId } = await import('../services/api');
                        const data = await getSimilarByImdbId(currentMovie.imdb_id);

                        if (data.results.length > 0) {
                            const enrichedTarget = data.results[0];
                            // Update current movie with enriched details (Plot, Genres, etc)
                            // Only update if we actually got better info
                            if (enrichedTarget.plot_outline && enrichedTarget.plot_outline.length > currentMovie.plot_outline.length) {
                                setCurrentMovie(prev => prev ? { ...prev, ...enrichedTarget, id: -1 } : enrichedTarget);
                            }

                            // Set similar (slice 1 to skip target)
                            setSimilar(data.results.slice(1));
                        }
                    } else if (currentMovie.id !== undefined) {
                        // Internal: Just similar
                        const data = await getSimilarMovies(currentMovie.id);
                        if (active) setSimilar(data);
                    }
                } catch (e) {
                    console.error("Failed to fetch details/similar", e);
                }
            }
            fetchDetails();
            setIsPlaying(false); // Reset player on internal nav
        }

        return () => {
            active = false;
        };
    }, [currentMovie]);

    const handlePlay = () => {
        setIsPlaying(true);
        startWatchTimer();
    };

    const startWatchTimer = () => {
        if (watchTimerRef.current) clearTimeout(watchTimerRef.current);
        hasLoggedRef.current = false;

        // Set timer for 5 seconds
        watchTimerRef.current = window.setTimeout(() => {
            logWatchHistory();
        }, 5000);
    };

    const logWatchHistory = async () => {
        if (!user || !currentMovie || hasLoggedRef.current) return;

        try {
            console.log("Logging history for:", currentMovie.title);
            const { error } = await supabase.from('watch_history').insert({
                user_id: user.id,
                movie_id: currentMovie.imdb_id, // Store IMDb ID for recommendations
                viewed_at: new Date().toISOString(),
                completed: false
            });

            if (error) console.error("Error logging history:", error);
            else hasLoggedRef.current = true;
        } catch (err) {
            console.error("Exception logging history:", err);
        }
    };

    // Cleanup timer on unmount or stop playing
    useEffect(() => {
        if (!isPlaying && watchTimerRef.current) {
            clearTimeout(watchTimerRef.current);
        }
        return () => {
            if (watchTimerRef.current) clearTimeout(watchTimerRef.current);
        };
    }, [isPlaying]);

    const handleRelatedClick = (newMovie: Movie) => {
        if (currentMovie) {
            setHistory(prev => [...prev, currentMovie]);
            setCurrentMovie(newMovie);
            // Scroll to top of modal content
            const modalContent = document.querySelector('.modal-content');
            if (modalContent) modalContent.scrollTop = 0;
        }
    };

    const handleBack = () => {
        if (history.length > 0) {
            const previous = history[history.length - 1];
            setHistory(prev => prev.slice(0, -1));
            setCurrentMovie(previous);
        }
    };

    if (!movie || !currentMovie) return null;

    const handleError = () => {
        // Fallback from HQ to LQ
        if (imgSrc === currentMovie.full_cover_url && currentMovie.cover_url) {
            setImgSrc(currentMovie.cover_url);
            return;
        }

        if (imgSrc === currentMovie.cover_url && currentMovie.poster_url && currentMovie.poster_url !== currentMovie.cover_url) {
            setImgSrc(currentMovie.poster_url);
        } else {
            console.log("Image failed:", currentMovie.title);
            // Log to backend if needed (as per previous task)
            setImgError(true);
        }
    };

    const showImage = imgSrc && !imgError;

    return (
        <AnimatePresence>
            {movie && (
                <motion.div
                    className="modal-overlay"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    onClick={onClose}
                >
                    <motion.div
                        className="modal-content glass-panel"
                        initial={{ scale: 0.9, opacity: 0, y: 20 }}
                        animate={{ scale: 1, opacity: 1, y: 0 }}
                        exit={{ scale: 0.9, opacity: 0, y: 20 }}
                        onClick={(e) => e.stopPropagation()}
                    >
                        {/* Navigation Controls */}
                        {history.length > 0 && (
                            <button className="nav-btn back-btn" onClick={handleBack}>
                                <ArrowLeft size={24} />
                            </button>
                        )}
                        <button className="nav-btn close-btn" onClick={onClose}>
                            <X size={24} />
                        </button>

                        <div className={`modal-hero ${isPlaying ? 'video-mode' : ''}`}>
                            {isPlaying ? (
                                <div className="video-container" style={{ width: '100%', height: '100%', background: '#000' }}>
                                    <iframe
                                        src={`https://vidsrc-embed.ru/embed/${currentMovie.kind === 'tv series' ? 'tv' : 'movie'}?imdb=tt${currentMovie.imdb_id}${user && profile?.nationality ? `&ds_lang=${profile.nationality}` : ''}`}
                                        style={{ width: '100%', height: '100%', border: 'none' }}
                                        allowFullScreen
                                        allow="autoplay; encrypted-media; fullscreen"
                                        title={currentMovie.title}
                                    />
                                    <button
                                        className="close-video-btn"
                                        onClick={() => setIsPlaying(false)}
                                        style={{
                                            position: 'absolute',
                                            top: '1rem',
                                            left: '1rem',
                                            zIndex: 20,
                                            background: 'rgba(0,0,0,0.7)',
                                            border: '1px solid #333',
                                            borderRadius: '50%',
                                            width: '36px', height: '36px',
                                            color: 'white',
                                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                                            cursor: 'pointer'
                                        }}
                                    >
                                        <ArrowLeft size={20} />
                                    </button>
                                </div>
                            ) : (
                                <>
                                    {showImage ? (
                                        <img
                                            src={imgSrc}
                                            alt={currentMovie.title}
                                            className="modal-image"
                                            referrerPolicy="no-referrer"
                                            onError={handleError}
                                        />
                                    ) : (
                                        <div className="modal-placeholder">
                                            <ImageOff size={48} className="placeholder-icon" />
                                        </div>
                                    )}
                                    <div className="modal-gradient"></div>

                                    <div className="modal-header-content">
                                        <h2 className="modal-title">{currentMovie.title}</h2>
                                        <div className="modal-meta-row">
                                            <span className="match-badge">{(currentMovie.score * 100).toFixed(0)}% {t.match}</span>
                                            <span className="meta-item"><Calendar size={14} /> {currentMovie.year || 'N/A'}</span>
                                            <span className="hd-badge">HD</span>
                                        </div>

                                        <div className="hero-actions" style={{ marginTop: '1.5rem', display: 'flex', gap: '1rem' }}>
                                            <button
                                                className="play-btn"
                                                onClick={handlePlay}
                                                disabled={!currentMovie.imdb_id}
                                                style={{
                                                    background: '#fff',
                                                    color: '#000',
                                                    padding: '0.8rem 2rem',
                                                    borderRadius: '4px',
                                                    fontSize: '1.2rem',
                                                    fontWeight: 'bold',
                                                    display: 'flex',
                                                    alignItems: 'center',
                                                    gap: '0.5rem',
                                                    cursor: currentMovie.imdb_id ? 'pointer' : 'not-allowed',
                                                    opacity: currentMovie.imdb_id ? 1 : 0.5,
                                                    border: 'none',
                                                    transition: 'transform 0.1s'
                                                }}
                                                onMouseOver={(e) => (e.currentTarget.style.transform = 'scale(1.05)')}
                                                onMouseOut={(e) => (e.currentTarget.style.transform = 'scale(1)')}
                                            >
                                                <Play fill="black" size={24} /> {t.play}
                                            </button>
                                        </div>
                                    </div>
                                </>
                            )}
                        </div>

                        <div className="modal-body">
                            <div className="modal-cols">
                                <div className="modal-left">
                                    <div className="plot-section">
                                        <p className="plot-text">{currentMovie.plot_outline}</p>
                                    </div>
                                </div>

                                <div className="modal-right">
                                    <div className="tags-section">
                                        <div className="tag-group">
                                            <span className="tag-label">Genres:</span>
                                            <div className="tag-list">
                                                {currentMovie.genres.split(',').map((g, i) => (
                                                    <span key={i} className="genre-pill">{g.trim()}</span>
                                                ))}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Similar Films Placeholder */}
                            <div className="similar-section">
                                <h3 className="similar-title">{t.moreLikeThis}</h3>
                                <div className="similar-grid">
                                    {similar.length > 0 ? (
                                        similar.map((simMovie, idx) => (
                                            <MovieCard
                                                key={simMovie.id || idx}
                                                movie={simMovie}
                                                index={idx}
                                                onClick={handleRelatedClick}
                                            />
                                        ))
                                    ) : (
                                        /* Skeletons while loading */
                                        [1, 2, 3, 4, 5].map(i => (
                                            <div key={i} style={{ aspectRatio: '2/3', background: '#252525', borderRadius: '4px', opacity: 0.5 }} className="skeleton-pulse" />
                                        ))
                                    )}
                                </div>
                            </div>
                        </div>
                    </motion.div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};
