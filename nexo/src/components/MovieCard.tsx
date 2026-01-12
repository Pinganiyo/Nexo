import { motion } from 'framer-motion';
import { Play, Info, ImageOff } from 'lucide-react';
import { Movie } from "../services/api";
import { useState, useEffect } from 'react';
import './MovieCard.css';

interface MovieCardProps {
    movie: Movie;
    index: number;
    onClick?: (movie: Movie) => void;
}

export const MovieCard = ({ movie, index, onClick }: MovieCardProps) => {
    const [imgSrc, setImgSrc] = useState<string | undefined>(movie.cover_url);
    const [imgError, setImgError] = useState(false);

    // Watch for updates in movie prop
    useEffect(() => {
        setImgSrc(movie.cover_url);
        setImgError(false);
    }, [movie]);

    const handleError = () => {
        // If we are currently showing cover_url and there is a different poster_url, try that
        if (imgSrc === movie.cover_url && movie.poster_url && movie.poster_url !== movie.cover_url) {
            setImgSrc(movie.poster_url);
        } else {
            setImgError(true);
        }
    };

    const showImage = imgSrc && !imgError;

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: index * 0.05, duration: 0.4, ease: "easeOut" }}
            whileHover={{
                scale: 1.15,
                transition: { duration: 0.3, delay: 0.3 } // Add delay to prevent accidental triggers
            }}
            className="netflix-card"
            onClick={() => onClick?.(movie)}
        >
            <div className="card-image-container">
                {showImage ? (
                    <img
                        src={imgSrc}
                        alt={movie.title}
                        className="card-image"
                        loading="lazy"
                        referrerPolicy="no-referrer"
                        onError={handleError}
                    />
                ) : (
                    <div className="card-placeholder">
                        <div className="placeholder-content">
                            <ImageOff size={24} className="placeholder-icon" />
                            <span className="placeholder-title">{movie.title}</span>
                        </div>
                    </div>
                )}

                <div className="card-overlay">
                    <div className="card-content">
                        <h3 className="card-title">{movie.title}</h3>
                        <div className="card-meta">
                            <span className="match-score">{(movie.score * 100).toFixed(0)}% Match</span>
                            <span className="card-year">{movie.year || 'N/A'}</span>
                        </div>
                        <div className="card-genres">
                            {movie.genres.split(',').slice(0, 2).map((g, i) => (
                                <span key={i} className="card-genre">{g.trim()}</span>
                            ))}
                        </div>

                        <div className="card-actions">
                            <button className="card-btn-icon filled">
                                <Play size={16} fill="currentColor" />
                            </button>
                            <div className="card-btn-icon">
                                <Info size={16} />
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </motion.div>
    );
};
