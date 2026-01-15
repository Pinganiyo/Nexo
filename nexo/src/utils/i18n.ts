export const translations = {
    en: {
        play: "Play",
        moreInfo: "More Info",
        trending: "Trending Now",
        scifi: "Sci-Fi & Space",
        action: "High Octane Action",
        moreLikeThis: "More Like This",
        genres: "Genres",
        match: "Match",
        becauseYouWatched: "Because you watched"
    },
    es: {
        play: "Reproducir",
        moreInfo: "Más Info",
        trending: "Tendencias",
        scifi: "Ciencia Ficción y Espacio",
        action: "Acción de Alto Octanaje",
        moreLikeThis: "Más como esto",
        genres: "Géneros",
        match: "Coincidencia",
        becauseYouWatched: "Porque viste"
    }
};

export type Language = 'en' | 'es';

export const getTranslation = (lang: string | undefined | null) => {
    // Default to 'en' if lang is null, undefined, or not found
    const key = (lang && translations[lang as Language]) ? (lang as Language) : 'en';
    return translations[key];
};
