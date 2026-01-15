from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import json
from pathlib import Path
from datetime import datetime

router = APIRouter(prefix="/logs", tags=["Logs"])

LOGS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "logs"
LOG_FILE = LOGS_DIR / "frontend_cover_errors.jsonl"

class CoverErrorLog(BaseModel):
    movie_id: str | int
    url: str | None = None
    component: str | None = None # e.g. "MovieDetails", "MovieCard"

@router.post("/cover-error")
async def log_cover_error(error_data: CoverErrorLog):
    try:
        LOGS_DIR.mkdir(exist_ok=True)
        
        entry = error_data.model_dump()
        entry["timestamp"] = datetime.now().isoformat()
        
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
            
        return {"status": "logged"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
