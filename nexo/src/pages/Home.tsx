import { useEffect, useState } from 'react';
import { getBlockbusters, searchMovies, Movie } from '../services/api';
import { MovieCard } from '../components/MovieCard';
import { Play, Info } from 'lucide-react';
import './Home.css';

import { MovieDetails } from '../components/MovieDetails';

export const Home = () => {
    const [heroMovie, setHeroMovie] = useState<Movie | null>(null);
    const [trending, setTrending] = useState<Movie[]>([]);
    const [scifi, setScifi] = useState<Movie[]>([]);
    const [action, setAction] = useState<Movie[]>([]);
    const [selectedMovie, setSelectedMovie] = useState<Movie | null>(null);

    useEffect(() => {
        const fetchContent = async () => {
            // 1. Trending / Blockbusters
            const bbData = await getBlockbusters();
            setTrending(bbData.results);

            // Set random hero from blockbusters
            if (bbData.results.length > 0) {
                const randomIdx = Math.floor(Math.random() * Math.min(5, bbData.results.length));
                setHeroMovie(bbData.results[randomIdx]);
            }

            // 2. Sci-Fi Row
            const scifiData = await searchMovies("Sci-Fi Space Future");
            setScifi(scifiData.results);

            // 3. Action Row
            const actionData = await searchMovies("Explosive Action Thriller");
            setAction(actionData.results);
        };
        fetchContent();
    }, []);

    const handleMovieClick = (movie: Movie) => {
        setSelectedMovie(movie);
    };

    return (
        <div className="home-page">
            {/* HERO SECTION */}
            {heroMovie && (
                <div className="hero-billboard">
                    <div className="hero-backdrop">
                        {heroMovie.cover_url ? (
                            <img src={heroMovie.cover_url} alt={heroMovie.title} className="hero-image" />
                        ) : (
                            <div className="hero-image" style={{ background: 'linear-gradient(to bottom, #444, #141414)' }}></div>
                        )}
                    </div>

                    <div className="hero-content fade-in">
                        <h1 className="hero-title">{heroMovie.title}</h1>
                        <p className="hero-overview">
                            {heroMovie.plot_outline}
                        </p>
                        <div className="hero-actions">
                            <button className="btn-hero btn-play" onClick={() => handleMovieClick(heroMovie)}>
                                <Play size={24} fill="currentColor" /> Play
                            </button>
                            <button className="btn-hero btn-more" onClick={() => handleMovieClick(heroMovie)}>
                                <Info size={24} /> More Info
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* ROWS */}
            <Row title="Trending Now" movies={trending} onMovieClick={handleMovieClick} />
            <Row title="Sci-Fi & Space" movies={scifi} onMovieClick={handleMovieClick} />
            <Row title="High Octane Action" movies={action} onMovieClick={handleMovieClick} />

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
