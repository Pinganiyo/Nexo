
import os
import sys
from pathlib import Path
from supabase import create_client
from dotenv import load_dotenv
import json
import numpy as np

# Load env variables
load_dotenv()

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def debug_recommendation_flow():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        print("❌ Missing credentials")
        return

    supabase = create_client(url, key)
    user_id = "d70f256f-bdad-4430-ada2-7c4aec68e3fc"

    print(f"--- Debugging User: {user_id} ---")

    # 1. Fetch History
    print("\n1. Fetching History...")
    resp = supabase.table('watch_history').select('*').eq('user_id', user_id).execute()
    history = resp.data
    
    if not history:
        print("❌ No history found for user.")
        return
        
    print(f"✅ Found {len(history)} history items.")
    hist_imdb_ids = [h['movie_id'] for h in history if h.get('movie_id')]
    print(f"   IMDb IDs from history: {hist_imdb_ids}")

    # 2. Fetch Movies by IMDb ID
    print("\n2. Fetching Movies from DB by IMDb ID...")
    if not hist_imdb_ids:
        print("❌ No IMDb IDs extracted.")
        return

    # Use exact query used in recommender.py
    movies_resp = supabase.table('movies')\
        .select('id, title, embedding, imdb_id')\
        .in_('imdb_id', hist_imdb_ids)\
        .execute()
    
    movies_data = movies_resp.data
    print(f"✅ Fetched {len(movies_data)} movies from DB.")
    
    found_imdb_ids = [m['imdb_id'] for m in movies_data]
    print(f"   Found IMDb IDs in DB: {found_imdb_ids}")
    
    missing = set(hist_imdb_ids) - set(found_imdb_ids)
    if missing:
        print(f"⚠️ Missing IMDb IDs in 'movies' table: {missing}")
        print("   (This explains why recommendations might fail: we can't get embeddings for movies not in our DB)")
    
    # 3. Check Embeddings
    print("\n3. Checking Embeddings...")
    vectors = []
    movies_map = {m['imdb_id']: m for m in movies_data}
    
    for item in history:
        imdb_val = item.get('movie_id')
        if imdb_val in movies_map:
            m = movies_map[imdb_val]
            emb = m.get('embedding')
            if emb:
                print(f"   ✅ Movie '{m.get('title')}' has embedding.")
                if isinstance(emb, str):
                    vectors.append(json.loads(emb))
                elif isinstance(emb, list):
                    vectors.append(emb)
            else:
                print(f"   ❌ Movie '{m.get('title')}' MISSING embedding.")
        else:
             print(f"   ❌ History Item {imdb_val} NOT in DB map.")

    print(f"\n   Total User Vectors: {len(vectors)}")
    
    if len(vectors) == 0:
        print("❌ result: [] (No vectors to average)")
        return

    # 4. Calc Average
    recent = vectors[:5]
    avg_vec = np.mean(recent, axis=0)
    print(f"✅ Generated Profile Vector (Dim: {len(avg_vec)})")
    
    # 5. Remote RPC Call
    print("\n5. Calling match_movies RPC...")
    try:
        rpc_resp = supabase.rpc(
            'match_movies',
            {
                'query_embedding': avg_vec.tolist(),
                'match_threshold': 0.1,
                'match_count': 10
            }
        ).execute()
        matches = rpc_resp.data
        print(f"✅ RPC returned {len(matches)} raw matches.")
        
        # Filter
        watched_internal_ids = {m['id'] for m in movies_data}
        final = []
        for m in matches:
            if m['id'] not in watched_internal_ids:
                final.append(m['id'])
        
        print(f"✅ Final Results after filtering watched: {len(final)} movies.")
        print(f"   IDs: {final}")
        
    except Exception as e:
        print(f"❌ RPC Error: {e}")

if __name__ == "__main__":
    debug_recommendation_flow()
