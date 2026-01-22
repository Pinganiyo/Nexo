"""
Endpoints de recomendación de películas
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from typing import Optional, List
from src.api.dependencies import get_recommender
from src.api.middleware import limiter
from src.services.recommender import MovieRecommender
from src.models.recommendation import (
    RecommendationRequest,
    RecommendationResponse
)
from fastapi import Request
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import imdb

router = APIRouter(prefix="/recommendations")


@router.post("/", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_recommendations(
    request: Request,
    req_body: RecommendationRequest,
):
    """
    Obtiene recomendaciones basadas en una descripción textual
    """
    try:
        # Get specific recommender for the requested strategy
        recommender = get_recommender(req_body.strategy)
        
        results = recommender.recommend(
            req_body.query, 
            req_body.top_k, 
            quality_weight=req_body.quality_weight
        )
        
        return RecommendationResponse(
            query=req_body.query,
            results=results,
            total_found=len(results)
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando recomendaciones: {str(e)}"
        )


@router.get("/by-movie/{movie_index}", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_similar_movies(
    request: Request,
    movie_index: int,
    top_k: int = Query(5, ge=1, le=50, description="Número de recomendaciones"),
    strategy: str = Query("optimized", description="Estrategia de embedding")
):
    """
    Obtiene películas similares a una película específica del catálogo
    """
    # Get specific recommender
    recommender = get_recommender(strategy)
    
    try:
        if movie_index < 0 or movie_index >= len(recommender.df):
            raise HTTPException(
                status_code=404,
                detail=f"Película no encontrada. Índice válido: 0-{len(recommender.df)-1}"
            )
        
        results = recommender.recommend_by_movie_id(movie_index, top_k)
        reference_movie = recommender.df.iloc[movie_index]
        
        return RecommendationResponse(
            query=f"Similar to: {reference_movie['title']} ({reference_movie.get('year', 'N/A')})",
            results=results,
            total_found=len(results)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando recomendaciones: {str(e)}"
        )

@router.get("/by-imdb/{imdb_id}", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_similar_movies_by_imdb(
    request: Request,
    imdb_id: str,
    top_k: int = Query(5, ge=1, le=50),
    strategy: str = Query("optimized")
):
    """
    Obtiene recomendaciones basadas en un ID de IMDb (usado por historial de usuario o discovery externo).
    Si la película no está en la BD, la scrapea de IMDb.
    """
    recommender = get_recommender(strategy)
    client_id = imdb_id.lower().replace('tt', '')
    
    # 1. Try to resolve via Database
    try:
        # Try as int first
        try:
            imdb_int = int(client_id)
            resp = recommender.supabase.table('movies').select('id, title, year').eq('imdb_id', imdb_int).execute()
        except ValueError:
             resp = recommender.supabase.table('movies').select('id, title, year').eq('imdb_id', client_id).execute()
             
        if resp.data:
            # Found in DB -> Use internal ID for fast similarity
            movie_data = resp.data[0]
            movie_id = movie_data['id']
            results = recommender.recommend_by_movie_id(movie_id, top_k)
            return RecommendationResponse(
                query=f"{movie_data['title']}",
                results=results,
                total_found=len(results)
            )

    except Exception as e:
        print(f"DB Lookup Error: {e}")
        pass

    # 2. Not in DB -> Scrape External
    try:
        print(f"🔍 IMDb ID {imdb_id} not in DB. Scraping details...")
        import requests
        import re
        import json
        from src.models.recommendation import MovieResult
        
        # Optimized JSON-LD Scraping
        url = f"https://www.imdb.com/title/tt{client_id.zfill(7)}/"
        headers = {
             "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
             "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"
        }
        
        response = requests.get(url, headers=headers, timeout=6)
        if response.status_code != 200:
             raise HTTPException(status_code=404, detail="IMDb page not found")
             
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract metadata from JSON-LD
        json_ld = soup.find('script', type='application/ld+json')
        data = {}
        if json_ld:
            try:
                data = json.loads(json_ld.string)
            except:
                pass
        
        title = data.get('name')
        if not title:
             h1 = soup.find('h1')
             title = h1.get_text(strip=True) if h1 else "Unknown"

        # Year
        year = None
        dp = data.get('datePublished')
        if dp:
            year = int(dp.split('-')[0])
            
        # Score
        score = 0.0
        if 'aggregateRating' in data:
            try:
                score = float(data['aggregateRating'].get('ratingValue', 0)) / 10.0
            except: pass

        # Genres
        genres = data.get('genre', [])
        if isinstance(genres, str): genres = [genres]
        genres_str = ", ".join(genres) if genres else "Unknown"
        
        # Plot
        plot = data.get('description', "")
        
        # Cover
        cover_url = data.get('image', None)

        # Build Target Movie Object
        target_movie = MovieResult(
            id=-1, # Flag as external
            title=title,
            year=year,
            genres=genres_str,
            plot_outline=plot,
            cover_url=cover_url,
            full_cover_url=cover_url,
            poster_url=cover_url,
            score=score,
            imdb_id=int(client_id) if client_id.isdigit() else 0,
            kind="movie"
        )
        
        # C. Get Recommendations via Plot
        similar_movies = []
        if plot:
            similar_movies = recommender.recommend(plot, top_k)
            
        # Return Target + Similar
        results = [target_movie] + similar_movies
        
        return RecommendationResponse(
            query=f"{title}",
            results=results,
            total_found=len(results)
        )

    except Exception as e:
        print(f"External Scrape Error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch external movie: {str(e)}")


@router.get("/user/{user_id}", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def get_user_recommendations(
    request: Request,
    user_id: str,
    top_k: int = Query(5, ge=1, le=20, description="Número de recomendaciones"),
    strategy: str = Query("optimized")
):
    """
    Obtiene recomendaciones personalizadas basadas en el historial del usuario.
    Regla: Si el usuario ha visto < 2 películas, devuelve lista vacía (o error 404 manejado por frontend).
    """
    recommender = get_recommender(strategy)
    
    try:
        results = recommender.recommend_for_user(user_id, top_k)
        
        # If no results (maybe history < 2), we return empty list but success status
        return RecommendationResponse(
            query=f"User History Recommendation: {user_id}",
            results=results,
            total_found=len(results)
        )
        
    except Exception as e:
        print(f"User Rec Error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generando recomendaciones de usuario: {str(e)}"
        )


@router.get("/user/{user_id}/discovery")
@limiter.limit("30/minute")
def get_user_discovery(
    request: Request,
    user_id: str,
    strategy: str = Query("optimized")
):
    """
    Returns extra personalized rows:
    - Because you watched X
    - Top Genre Y
    """
    recommender = get_recommender(strategy)
    try:
        data = recommender.get_discovery_sections(user_id)
        return data
    except Exception as e:
        print(f"User Discovery Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/search", response_model=RecommendationResponse)
@limiter.limit("30/minute")
def search_movies(
    request: Request,
    q: str = Query(..., min_length=2, description="Descripción de la película"),
    limit: int = Query(5, ge=1, le=50, description="Número de resultados"),
    quality_weight: float = Query(0.0, ge=0.0, le=1.0, description="Peso de calidad (0=Semántico, 1=Popular)"),
    strategy: str = Query("optimized", description="Estrategia de embedding"),
    external: bool = Query(False, description="Search externally on IMDb for missing movies")
):
    """
    Búsqueda de películas por query string (alternativa GET a POST).
    Soporta búsqueda directa por IMDb ID (ej: tt1757678).
    Soporta búsqueda externa (Discovery Mode).
    """
    recommender = get_recommender(strategy)
    external_results = []
    
    # --- EXTERNAL DISCOVERY MODE ---
    if external and len(q) > 2:
        try:
            print(f"🌍 External Discovery (Scraping) for: {q}")
            import requests
            import re
            from bs4 import BeautifulSoup
            import concurrent.futures
            import imdb as imdb_lib
            from src.models.recommendation import MovieResult
            
            # 1. Search IMDb (HTML Scraping) -> Get List of IDs
            url = f"https://www.imdb.com/search/title/?title={q}&title_type=feature"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"
            }
            
            resp = requests.get(url, headers=headers, timeout=8)
            imdb_ids = []
            
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                items = soup.select('li.ipc-metadata-list-summary-item')
                
                # Extract IDs from the list
                for item in items[:10]: # Check top 10 from list
                    try:
                        link_tag = item.select_one('a.ipc-title-link-wrapper')
                        if link_tag:
                            href = link_tag.get('href') # /title/tt12345/
                            match = re.search(r'(tt\d+)', href)
                            if match:
                                mid_str = match.group(1)
                                mid_int = int(mid_str.replace("tt", ""))
                                imdb_ids.append(mid_int)
                    except:
                        continue
            
            # 2. Check DB for duplicates
            existing_ids = set()
            if imdb_ids:
                try:
                    resp = recommender.supabase.table('movies').select('imdb_id').in_('imdb_id', imdb_ids).execute()
                    for row in resp.data:
                        existing_ids.add(row['imdb_id'])
                except:
                    pass
            
            # 3. Filter NEW IDs
            new_ids = [mid for mid in imdb_ids if mid not in existing_ids]
            # Limit to top 10 (User requested 10)
            new_ids = new_ids[:10]
            
            print(f"🌍 Found {len(new_ids)} new external movies. Fetching details parallel...")

            # 4. Fetch Details for each NEW ID in Parallel
            def fetch_external_details(mid_int):
                try:
                    import json
                    mid_str = str(mid_int).zfill(7)
                    c_url = f"https://www.imdb.com/title/tt{mid_str}/"
                    
                    # Single Request for EVERYTHING
                    c_resp = requests.get(c_url, headers=headers, timeout=6)
                    if c_resp.status_code != 200:
                        return None
                        
                    soup = BeautifulSoup(c_resp.text, 'html.parser')
                    
                    # Extract from JSON-LD (Fastest & Most reliable)
                    json_ld = soup.find('script', type='application/ld+json')
                    data = {}
                    if json_ld:
                        try:
                            data = json.loads(json_ld.string)
                        except:
                            pass
                    
                    # Title
                    title = data.get('name')
                    if not title:
                         h1 = soup.find('h1')
                         title = h1.get_text(strip=True) if h1 else "Unknown"
                    
                    # Year (extract from datePublished or parsing page)
                    year = None
                    dp = data.get('datePublished')
                    if dp:
                        year = int(dp.split('-')[0])
                    
                    # Score
                    score = 0.0
                    if 'aggregateRating' in data:
                        try:
                            score = float(data['aggregateRating'].get('ratingValue', 0)) / 10.0 # Normalize 0-1 if needed, or keep 0-10. App seems to use 0-10 for display?
                            # DB uses 0-1 similarity, but visually we might show score. 
                            # Checking app... MovieCard shows "score". If it's % match it's 0-1. If it's IMDb it's 0-10. 
                            # Let's normalize to 0-1 for "score" field since that's what semantic search returns (similarity).
                            # Actually, frontend: (currentMovie.score * 100).toFixed(0)}%
                            # So we should provide 0-1 range.
                            score = score / 10.0
                        except: pass
                        
                    # Genres
                    genres = data.get('genre', [])
                    if isinstance(genres, str): genres = [genres]
                    genre_str = ", ".join(genres) if genres else "Unknown"
                    
                    # Plot
                    plot = data.get('description', "")
                    
                    # Cover
                    cover_url = data.get('image', None)
                    
                    return MovieResult(
                        id=-1,
                        title=title,
                        year=year,
                        genres=genre_str,
                        plot_outline=plot,
                        cover_url=cover_url,
                        full_cover_url=cover_url,
                        poster_url=cover_url,
                        score=score,
                        imdb_id=mid_int,
                        kind="movie"
                    )
                except Exception as ex:
                    print(f"Error fetching details for {mid_int}: {ex}")
                    return None

            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
                futures = {executor.submit(fetch_external_details, mid): mid for mid in new_ids}
                for future in concurrent.futures.as_completed(futures):
                    res = future.result()
                    if res:
                        external_results.append(res)
            
        except Exception as e:
            print(f"External Search Error: {e}")
            pass


    # 1. Check for IMDb ID (Special Case - Return immediately if ID search)
    if q.lower().startswith("tt") and q[2:].isdigit():
        imdb_id = q.lower()
        clean_id = imdb_id.replace("tt", "")
        
        target_movie = None
        similar_movies = []
        
        # A. Try Database
        try:
            # Query by imdb_id
            resp = recommender.supabase.table('movies').select('*').eq('imdb_id', int(clean_id)).execute()
            if resp.data:
                # Found in DB
                db_item = resp.data[0]
                target_movie = recommender._map_item_to_result(db_item)
                
                # Fetch similar movies using DB ID
                try:
                    similar_movies = recommender.recommend_by_movie_id(db_item['id'], top_k=limit)
                except Exception as e:
                    print(f"Similar by ID error: {e}")
                    
        except Exception as e:
            print(f"DB Lookup Error: {e}")
            pass 
        
        # B. Scrape IMDb (Fallback)
        if not target_movie:
            try:
                print(f"🔍 IMDb ID not in DB. Fetching metadata (JSON-LD)... {imdb_id}")
                import requests
                import re
                import json
                
                # Optimized JSON-LD Scraping
                url = f"https://www.imdb.com/title/tt{clean_id.zfill(7)}/"
                headers = {
                     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                     "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"
                }
                
                response = requests.get(url, headers=headers, timeout=6)
                if response.status_code != 200:
                     print(f"IMDb ID lookup failed: {response.status_code}")
                     # If we can't find it, we can't do anything
                else:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Extract metadata from JSON-LD
                    json_ld = soup.find('script', type='application/ld+json')
                    data = {}
                    if json_ld:
                        try:
                            data = json.loads(json_ld.string)
                        except:
                            pass
                    
                    title = data.get('name')
                    if not title:
                         h1 = soup.find('h1')
                         title = h1.get_text(strip=True) if h1 else "Unknown"

                    # Year
                    year = None
                    dp = data.get('datePublished')
                    if dp:
                        year = int(dp.split('-')[0])
                        
                    # Score
                    score = 0.0
                    if 'aggregateRating' in data:
                        try:
                            score = float(data['aggregateRating'].get('ratingValue', 0)) / 10.0
                        except: pass

                    # Genres
                    genres = data.get('genre', [])
                    if isinstance(genres, str): genres = [genres]
                    genres_str = ", ".join(genres) if genres else "Unknown"
                    
                    # Plot
                    plot = data.get('description', "")
                    
                    # Cover
                    cover_url = data.get('image', None)
                        
                    # Build Result
                    from src.models.recommendation import MovieResult
                    target_movie = MovieResult(
                        id=-1,
                        title=title,
                        year=year,
                        genres=genres_str,
                        plot_outline=plot,
                        cover_url=cover_url,
                        full_cover_url=cover_url,
                        poster_url=cover_url,
                        score=score,
                        imdb_id=int(clean_id),
                        kind="movie"
                    )
                    
                    # Find similar movies using the fetched PLOT
                    if plot:
                        print(f"🔍 Searching similar for fetched plot: {plot[:50]}...")
                        similar_movies = recommender.recommend(plot, limit)
                        
            except Exception as e:
                 print(f"❌ External Fetch Failed: {e}")
                 pass
        # Return Combined Results
        if target_movie:
            # Add target movie at the TOP
            # If we had external_results (unlikely if query was TT ID), we can append them or ignore
            # Since this is a specific ID search, focusing on that ID is better.
            results = [target_movie] + similar_movies
            return RecommendationResponse(
                query=f"{target_movie.title} & Similar", 
                results=results, 
                total_found=len(results)
            )

    # 2. Normal Semantic Search
    try:
        internal_results = recommender.recommend(q, limit, quality_weight=quality_weight)
        
        # MERGE RESULTS: External first, then Internal
        combined_results = external_results + internal_results
        
        return RecommendationResponse(
            query=q,
            results=combined_results,
            total_found=len(combined_results)
        )
    
    except Exception as e:
        # If internal fails but we have external, return external?
        if external_results:
             return RecommendationResponse(
                query=q,
                results=external_results,
                total_found=len(external_results)
            )
        raise HTTPException(
            status_code=500,
            detail=f"Error en búsqueda: {str(e)}"
        )
