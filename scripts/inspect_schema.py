
import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

try:
    res = supabase.table('profiles').select('*').limit(1).execute()
    if res.data:
        keys = list(res.data[0].keys())
        print(f"KEYS: {keys}")
    else:
        print("Table is empty")
except Exception as e:
    print(e)
