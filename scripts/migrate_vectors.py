import os
import sys
import asyncio
import numpy as np
import pandas as pd
from pathlib import Path
from tqdm.asyncio import tqdm
from supabase import create_client, Client
from dotenv import load_dotenv

# Add project root to python path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from src.config.settings import MOVIES_PARQUET, get_embedding_file

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("❌ ERROR: Missing Supabase credentials in .env")
    sys.exit(1)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

async def migrate():
    print("🚀 Starting Vector Migration to Supabase...")
    
    # 1. Load Data
    print(f"📂 Loading movies from {MOVIES_PARQUET}...")
    df = pd.read_parquet(MOVIES_PARQUET)
    
    # Check for legacy/optimized strategy first, fallback to full
    STRATEGY = "optimized"
    emb_path = get_embedding_file(STRATEGY)
    if not emb_path.exists():
        print(f"⚠️ Strategy '{STRATEGY}' not found, valid checking 'full'")
        STRATEGY = "full"
        emb_path = get_embedding_file(STRATEGY)
    
    print(f"🧠 Loading embeddings from {emb_path}...")
    embeddings = np.load(emb_path)
    
    if len(df) != len(embeddings):
        print(f"❌ SIZE MISMATCH: DF ({len(df)}) vs Embeddings ({len(embeddings)})")
        sys.exit(1)
        
    print(f"✅ Data Loaded. records={len(df)}")

    # 2. Upload Batch
    BATCH_SIZE = 100
    total = len(df)
    
    # Calculate quality score if missing (same logic as recommender)
    if "quality_score" not in df.columns:
         print("📊 Computing quality scores...")
         df["rating_val"] = pd.to_numeric(df["rating"], errors='coerce').fillna(0)
         df["rating_norm"] = df["rating_val"] / 10.0
         votes_clean = df["votes"].astype(str).str.replace(',', '', regex=False)
         votes_numeric = pd.to_numeric(votes_clean, errors='coerce').fillna(0)
         df["votes_log"] = np.log1p(votes_numeric)
         max_log_votes = df["votes_log"].max()
         df["votes_norm"] = df["votes_log"] / max_log_votes if max_log_votes > 0 else 0
         df["quality_score"] = (0.7 * df["rating_norm"]) + (0.3 * df["votes_norm"])

    successful = 0
    failed = 0
    
    # Prepare list for batch insert
    records = []
    
    print("📤 Uploading batches...")
    for idx, row in tqdm(df.iterrows(), total=total):
        # Convert numpy types to python native
        vector = embeddings[idx].tolist()
        
        # Clean data for JSON text
        def clean_val(v):
            if pd.isna(v): return None
            return v
        
        def safe_int(val):
            if pd.isna(val): return None
            try:
                # Handle strings with commas, floats as strings, or pure floats
                s = str(val).replace(',', '')
                return int(float(s))
            except:
                return None

        record = {
            "id": int(idx), 
            "title": row["title"],
            "year": int(row["year"]) if pd.notna(row.get("year")) else None,
            "genres": row.get("genres"),
            "plot_outline": row.get("plot outline"),
            "cover_url": row.get("cover url"),
            "full_cover_url": row.get("full-size cover url"),
            "rating": float(row["rating"]) if pd.notna(row.get("rating")) else None,
            "votes": safe_int(row.get("votes")),
            "score": float(row["quality_score"]),
            "imdb_id": safe_int(row.get("imdbID")),
            "kind": row.get("kind"),
            "embedding": vector
        }
        
        records.append(record)
        
        if len(records) >= BATCH_SIZE:
            try:
                # Perform upsert
                data, count = supabase.table("movies").upsert(records).execute()
                successful += len(records)
            except Exception as e:
                print(f"\n❌ Batch Error: {str(e)}")
                failed += len(records)
            
            records = []
            
    # Final batch
    if records:
        try:
            supabase.table("movies").upsert(records).execute()
            successful += len(records)
        except Exception as e:
            print(f"\n❌ Final Batch Error: {str(e)}")
            failed += len(records)
            
    print(f"\n🏁 Migration Complete. Success: {successful}, Failed: {failed}")

if __name__ == "__main__":
    asyncio.run(migrate())
