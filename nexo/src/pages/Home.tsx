import { useEffect, useState } from 'react';
import { getBlockbusters, getMoviesByGenre, Movie, getUserRecommendations, getUserDiscovery } from '../services/api'; // Added getUserDiscovery
import { MovieCard } from '../components/MovieCard';
import { Play, Info } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import './Home.css';

import { MovieDetails } from '../components/MovieDetails';
import { getTranslation } from '../utils/i18n';


export const Home = () => {
    const [heroMovie, setHeroMovie] = useState<Movie | null>(null);
    const [heroIndex, setHeroIndex] = useState<number>(0);
    const [blockbusters, setBlockbusters] = useState<Movie[]>([]);

    const [trending, setTrending] = useState<Movie[]>([]);
    const [scifi, setScifi] = useState<Movie[]>([]);
    const [action, setAction] = useState<Movie[]>([]);
    const [selectedMovie, setSelectedMovie] = useState<Movie | null>(null);
    const [personalRecs, setPersonalRecs] = useState<Movie[]>([]);
    const [personalReason, setPersonalReason] = useState<string>("");

    // New State for Discovery
    const [discovery, setDiscovery] = useState<any>(null);

    const { user, profile } = useAuth();
    const t = getTranslation(profile?.nationality);

    useEffect(() => {
        const fetchContent = async () => {
            // ... existing block ...
            const start = performance.now();
            try {
                // Fetch all rows in parallel for maximum speed
                const [bbData, scifiData, actionData] = await Promise.all([
                    getBlockbusters(),
                    getMoviesByGenre("Sci-Fi"),
                    getMoviesByGenre("Action")
                ]);

                setTrending(bbData.results);
                setScifi(scifiData.results);
                setAction(actionData.results);

                // Keep top 5 blockbusters for Hero Rotation
                const topMovies = bbData.results.slice(0, 5);
                setBlockbusters(topMovies);
                if (topMovies.length > 0) {
                    setHeroMovie(topMovies[0]);
                }

                console.log(`🚀 Data loaded in ${Math.round(performance.now() - start)}ms`);
            } catch (err) {
                console.error("Error loading home content:", err);
            }
        };
        fetchContent();
    }, []);

    // Rotation Effect
    useEffect(() => {
        if (blockbusters.length <= 1) return;

        const interval = setInterval(() => {
            setHeroIndex((prev) => {
                const nextIndex = (prev + 1) % blockbusters.length;
                setHeroMovie(blockbusters[nextIndex]);
                return nextIndex;
            });
        }, 8000); // Rotate every 8 seconds

        return () => clearInterval(interval);
    }, [blockbusters]);

    // Fetch personal history recommendations
    useEffect(() => {
        const fetchPersonalRecs = async () => {
            if (!user) {
                setPersonalRecs([]);
                setDiscovery(null);
                return;
            }

            try {
                // 1. General Recs
                const recData = await getUserRecommendations(user.id, 15);

                if (recData && recData.results && recData.results.length > 0) {
                    setPersonalRecs(recData.results);
                    setPersonalReason(t.recommended);
                } else {
                    setPersonalRecs([]);
                }

                // 2. Discovery Sections
                const discData = await getUserDiscovery(user.id);
                if (discData) {
                    setDiscovery(discData);
                }

            } catch (err) {
                console.error("Error fetching personal recs:", err);
            }
        };

        fetchPersonalRecs();
    }, [user, selectedMovie, t]); // Re-fetch if user, selection, or language changes

    const handleMovieClick = (movie: Movie) => {
        setSelectedMovie(movie);
    };

    return (
        <div className="home-page">
            {/* HERO SECTION */}
            {heroMovie && (
                <div className="hero-billboard" key={heroMovie.id}> {/* Key forces re-render for transition if handled by CSS animation, but CSS transition on bg image is better handled by a steady container if possible. Simplest way for "cool transition" is a fade keyframe on the content/bg. */}
                    <div className="hero-backdrop">
                        {heroMovie.full_cover_url ? (
                            <img src={heroMovie.full_cover_url} alt={heroMovie.title} className="hero-image fade-in-image" />
                        ) : heroMovie.cover_url ? (
                            <img src={heroMovie.cover_url} alt={heroMovie.title} className="hero-image fade-in-image" />
                        ) : (
                            <div className="hero-image" style={{ background: 'linear-gradient(to bottom, #444, #141414)' }}></div>
                        )}
                        <div className="hero-vignette"></div>
                    </div>

                    <div className="hero-content fade-in">
                        <h1 className="hero-title">{heroMovie.title}</h1>
                        <p className="hero-overview">
                            {heroMovie.plot_outline}
                        </p>
                        <div className="hero-actions">
                            <button className="btn-hero btn-play" onClick={() => handleMovieClick(heroMovie)}>
                                <Play size={24} fill="currentColor" /> {t.play}
                            </button>
                            <button className="btn-hero btn-more" onClick={() => handleMovieClick(heroMovie)}>
                                <Info size={24} /> {t.moreInfo}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* ROWS */}{/* Personal Recs */}
            {personalRecs.length > 0 && (
                <Row title={personalReason} movies={personalRecs} onMovieClick={handleMovieClick} />
            )}

            <Row title={t.trending} movies={trending} onMovieClick={handleMovieClick} />
            <Row title={t.scifi} movies={scifi} onMovieClick={handleMovieClick} />
            <Row title={t.action} movies={action} onMovieClick={handleMovieClick} />

            {/* Discovery: Because You Watched */}
            {discovery?.last_watched?.results?.length > 0 && (
                <Row
                    title={`${t.becauseYouWatched} ${discovery.last_watched.title}`}
                    movies={discovery.last_watched.results}
                    onMovieClick={handleMovieClick}
                />
            )}

            {/* Discovery: Top Genre */}
            {discovery?.top_genre?.results?.length > 0 && (
                <Row
                    title={`${t.becauseYouLiked} ${discovery.top_genre.genre}`}
                    movies={discovery.top_genre.results}
                    onMovieClick={handleMovieClick}
                />
            )}

            {/* MOVIE DETAILS MODAL */}
            <MovieDetails movie={selectedMovie} onClose={() => setSelectedMovie(null)} />
        </div>
    );
};

const Row = ({ title, movies, onMovieClick }: { title: string, movies: Movie[], onMovieClick: (m: Movie) => void }) => {
    if (!movies.length) return null;

    return (
        <div className="row-container">
            <h2 className="row-header">{title}</h2>
            <div className="row-scroller">
                {movies.map((movie, idx) => (
                    <div key={idx} className="row-item">
                        <MovieCard movie={movie} index={idx} onClick={onMovieClick} />
                    </div>
                ))}
            </div>
        </div>
    )
}
