
import os
import sys
from pathlib import Path
from supabase import create_client
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def check_schema():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        print("❌ Missing credentials")
        return

    supabase = create_client(url, key)

    print("--- 1. Check Movies Table Schema (First row) ---")
    resp = supabase.table('movies').select('*').limit(1).execute()
    if resp.data:
        m = resp.data[0]
        print(f"ID: {m.get('id')} (Type: {type(m.get('id'))})")
        print(f"IMDb ID: {m.get('imdb_id')} (Type: {type(m.get('imdb_id'))})")
        print(f"Title: {m.get('title')}")
    else:
        print("No movies found.")

    print("\n--- 2. Try to Insert Fake History with IMDb ID to see if it fails ---")
    # We won't actually insert, just checking if we can select by ID = 99999999
    
if __name__ == "__main__":
    check_schema()
