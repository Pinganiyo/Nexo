from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List
from src.data.preprocessor import EMBEDDING_STRATEGIES, save_custom_strategy
from src.embeddings.generator import generate_embeddings
from src.services.recommender import MovieRecommender

router = APIRouter(prefix="/strategies")

class StrategyCreate(BaseModel):
    key: str
    name: str
    description: str
    fields: List[str]
    template: str

@router.get("/")
def list_strategies():
    """List all available embedding strategies"""
    return EMBEDDING_STRATEGIES

@router.post("/")
def create_strategy(strategy: StrategyCreate):
    """Create a new embedding strategy"""
    if strategy.key in EMBEDDING_STRATEGIES:
        raise HTTPException(status_code=400, detail="Strategy key already exists")
    
    data = {
        "name": strategy.name,
        "description": strategy.description,
        "fields": strategy.fields,
        "template": strategy.template
    }
    
    save_custom_strategy(strategy.key, data)
    return {"status": "created", "strategy": strategy.key, "data": data}

def run_generation_task(strategy: str):
    """Background task wrapper"""
    print(f"🔄 Starting background generation for {strategy}")
    generate_embeddings(strategy=strategy)
    # Reload recommender if needed? Recommender is singleton, depends on strategy passed to init.
    # The dashboard will instantiate a new Recommender(strategy=...) so it's fine.

@router.post("/{strategy}/generate")
def generate_strategy_embeddings(strategy: str, background_tasks: BackgroundTasks):
    """Trigger embedding generation for a strategy"""
    if strategy not in EMBEDDING_STRATEGIES:
        raise HTTPException(status_code=404, detail="Strategy not found")
        
    background_tasks.add_task(run_generation_task, strategy)
    return {"status": "processing", "message": f"Generating embeddings for {strategy} in background"}
