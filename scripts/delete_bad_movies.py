
import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# Movies with invalid titles or bad data
BAD_IDS = [3432]  # Add other IDs if found

def clean_database():
    print("Deleting bad movies...")
    for mid in BAD_IDS:
        try:
            res = supabase.table('movies').delete().eq('id', mid).execute()
            print(f"Deleted ID {mid}: {res}")
        except Exception as e:
            print(f"Error deleting {mid}: {e}")

if __name__ == "__main__":
    clean_database()
