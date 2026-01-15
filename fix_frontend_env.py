import os

content = """VITE_SUPABASE_URL=https://kopukmmeeojexxosdnug.supabase.co
VITE_SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImtvcHVrbW1lZW9qZXh4b3NkbnVnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3Njc4NzUyNjMsImV4cCI6MjA4MzQ1MTI2M30.IITGvAg6_6vi913aZDEOyxmSeMo8IlfSHPd6DdUUurU
"""

with open("nexo/.env", "w", encoding="utf-8") as f:
    f.write(content)
    
print("✅ nexo/.env file created successfully")
