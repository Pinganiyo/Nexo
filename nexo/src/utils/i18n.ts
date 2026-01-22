export const translations = {
    en: {
        play: "Play",
        moreInfo: "More Info",
        trending: "Blockbusters",
        scifi: "Sci-Fi & Space",
        action: "High Octane Action",
        moreLikeThis: "More Like This",
        genres: "Genres",
        match: "Match",
        becauseYouWatched: "Because you watched",
        recommended: "Recommended for you",
        becauseYouLiked: "Because you like"
    },
    es: {
        play: "Reproducir",
        moreInfo: "Más Info",
        trending: "Las más aclamadas",
        scifi: "Ciencia Ficción y Espacio",
        action: "Acción",
        moreLikeThis: "Más como esto",
        genres: "Géneros",
        match: "Coincidencia",
        becauseYouWatched: "Porque viste",
        recommended: "Recomendado para ti",
        becauseYouLiked: "Porque te gusta"
    }
};

export type Language = 'en' | 'es';

export const getTranslation = (lang: string | undefined | null) => {
    // Default to 'en' if lang is null, undefined, or not found
    const key = (lang && translations[lang as Language]) ? (lang as Language) : 'en';
    return translations[key];
};
