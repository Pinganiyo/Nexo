
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config.settings import PROJECT_ROOT
from supabase import create_client

def debug_recommendations():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        print("❌ Missing credentials")
        return

    supabase = create_client(url, key)

    print("--- 1. Checking Watch History ---")
    # Get the most recent user interacting
    resp = supabase.table('watch_history').select('user_id').order('viewed_at', desc=True).limit(1).execute()
    if not resp.data:
        print("[FAIL] No watch history found at all.")
        return
    
    user_id = resp.data[0]['user_id']
    print(f"[INFO] Analyzing User: {user_id}")

    # Fetch History with Join
    print("\n--- 2. Fetching Joined History ---")
    try:
        response = supabase.table('watch_history')\
            .select('movie_id, viewed_at, movies(id, title, genres, embedding)')\
            .eq('user_id', user_id)\
            .order('viewed_at', desc=True)\
            .execute()
        
        history = response.data
        print(f"Found {len(history)} items in history.")
        
        valid_items = 0
        for i, item in enumerate(history):
            movie = item.get('movies')
            mid = item.get('movie_id')
            print(f"Item {i+1}: MovieID in History: {mid}")
            
            if not movie:
                print(f"   [FAIL] MATCH FAIL: Could not join with 'movies' table. movie_id {mid} might not exist in movies table.")
            elif not movie.get('embedding'):
                 print(f"   [WARN] NO EMBEDDING: Movie '{movie.get('title')}' has no embedding.")
            else:
                print(f"   [OK] {movie.get('title')} (ID: {movie.get('id')})")
                valid_items += 1
                
        if valid_items < 2:
            print(f"\n[FAIL] Check: User has {valid_items} valid movies (needs 2).")
        else:
             print(f"\n[PASS] Check: User has {valid_items} valid movies. Logic should work.")
             
             # Test recommendation
             print("\n--- 3. Testing Recommendation Logic ---")
             
             # We need to simulate the averaging logic here to confirm
             import json
             import numpy as np
             
             vectors = []
             for item in history:
                m = item['movies']
                if m and m.get('embedding'):
                    emb = m['embedding']
                    if isinstance(emb, str):
                        vectors.append(json.loads(emb))
                    else:
                        vectors.append(emb)
                        
             if vectors:
                 # Avg top 5
                 recent = vectors[:5]
                 avg_vec = np.mean(recent, axis=0)
                 print(f"[INFO] Generated User Vector from {len(recent)} items.")
                 
                 rpc_resp = supabase.rpc(
                    'match_movies',
                    {
                        'query_embedding': avg_vec.tolist(),
                        'match_threshold': 0.1,
                        'match_count': 5
                    }
                ).execute()
                 print(f"Supabase RPC returned {len(rpc_resp.data) if rpc_resp.data else 0} matches.")
             else:
                 print("[FAIL] Could not generate test vector.")

    except Exception as e:
        print(f"[ERROR] Exception: {e}")

if __name__ == "__main__":
    debug_recommendations()
