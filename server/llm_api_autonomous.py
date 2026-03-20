"""
FastAPI server for Security LLM Assistant with Autonomous Data Collection
Automatically updates knowledge base on a schedule
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import os
import sys
import faiss
from sentence_transformers import SentenceTransformer
from llama_cpp import Llama
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import pytz

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.autonomous_collector import AutonomousCollector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Security LLM API (Autonomous)", version="2.0.0")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class QueryRequest(BaseModel):
    query: str

class SourceItem(BaseModel):
    title: str
    source: str

class QueryResponse(BaseModel):
    query: str
    answer: str
    sources: list[SourceItem]

class StatsResponse(BaseModel):
    total_reports: int
    by_source: dict
    last_updated: str
    status: str

# Global variables
embedding_model = None
faiss_index = None
data = None
llm = None
collector = None
scheduler = None

def load_models():
    """Load all required models and data"""
    global embedding_model, faiss_index, data, llm, collector
    
    logger.info("Loading embedding model...")
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    
    logger.info("Loading FAISS index...")
    faiss_index = faiss.read_index("data/security_reports.index")
    
    logger.info("Loading processed data...")
    with open("data/processed_reports.json", "r") as f:
        data = json.load(f)
    
    logger.info("Loading LLM model...")
    model_path = "models/llama-3.2-1b-instruct-q4_k_m.gguf"
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model not found at {model_path}")
    llm = Llama(model_path=model_path, n_ctx=2048, n_threads=4)
    
    logger.info("Initializing autonomous collector...")
    collector = AutonomousCollector()

def retrieve_context(query: str, k: int = 3) -> list:
    """Retrieve relevant documents from FAISS index"""
    query_embedding = embedding_model.encode([query])
    distances, indices = faiss_index.search(query_embedding.astype('float32'), k)
    
    results = []
    for idx in indices[0]:
        if idx != -1 and idx < len(data):
            results.append(data[idx])
    return results

def generate_answer(query: str, context_items: list) -> str:
    """Generate answer using LLM with context"""
    context_text = "\n\n".join([item["text"] for item in context_items])
    
    prompt = f"""You are a specialized security assistant for vulnerability assessment and Web3 auditing. 
Use the following context from bug bounty reports to answer the user's query. 
If the context doesn't contain the answer, use your general security knowledge but prioritize the context.

Context:
{context_text}

User Query: {query}

Answer:"""
    
    response = llm(prompt, max_tokens=512, stop=["User Query:", "Context:"], echo=False)
    return response["choices"][0]["text"].strip()

def autonomous_update_task():
    """Background task to update knowledge base"""
    logger.info("Running autonomous data collection task...")
    try:
        collector.update_knowledge_base()
        
        # Reload data and index
        global data, faiss_index
        with open("data/processed_reports.json", "r") as f:
            data = json.load(f)
        faiss_index = faiss.read_index("data/security_reports.index")
        
        stats = collector.get_stats()
        logger.info(f"Knowledge base updated. Stats: {stats}")
    except Exception as e:
        logger.error(f"Error in autonomous update task: {e}")

def start_scheduler():
    """Start background scheduler for autonomous updates"""
    global scheduler
    
    scheduler = BackgroundScheduler(timezone=pytz.UTC)
    
    # Run every 6 hours
    scheduler.add_job(
        autonomous_update_task,
        'interval',
        hours=6,
        id='autonomous_update',
        name='Autonomous Data Collection'
    )
    
    scheduler.start()
    logger.info("Scheduler started - will update knowledge base every 6 hours")

@app.on_event("startup")
async def startup_event():
    """Load models and start scheduler on startup"""
    try:
        load_models()
        logger.info("Models loaded successfully")
        start_scheduler()
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown scheduler gracefully"""
    global scheduler
    if scheduler:
        scheduler.shutdown()
        logger.info("Scheduler shutdown")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service": "Security LLM API (Autonomous)",
        "version": "2.0.0"
    }

@app.post("/api/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    """Main query endpoint"""
    try:
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Retrieve relevant context
        context_items = retrieve_context(request.query)
        
        # Generate answer
        answer = generate_answer(request.query, context_items)
        
        # Format sources
        sources = [
            SourceItem(
                title=item["metadata"]["title"],
                source=item["metadata"]["source"]
            )
            for item in context_items
        ]
        
        return QueryResponse(
            query=request.query,
            answer=answer,
            sources=sources
        )
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status", response_model=StatsResponse)
async def status_endpoint():
    """Get system and knowledge base status"""
    try:
        stats = collector.get_stats()
        return StatsResponse(
            total_reports=stats["total_reports"],
            by_source=stats["by_source"],
            last_updated=stats["last_updated"],
            status="running"
        )
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/update-now")
async def trigger_update():
    """Manually trigger knowledge base update"""
    try:
        logger.info("Manual update triggered by user")
        autonomous_update_task()
        stats = collector.get_stats()
        return {
            "status": "success",
            "message": "Knowledge base updated",
            "stats": stats
        }
    except Exception as e:
        logger.error(f"Error triggering update: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/scheduler-status")
async def scheduler_status():
    """Get scheduler status and next run time"""
    try:
        if scheduler:
            jobs = scheduler.get_jobs()
            job_info = []
            for job in jobs:
                job_info.append({
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": str(job.next_run_time),
                    "trigger": str(job.trigger)
                })
            return {
                "scheduler_running": scheduler.running,
                "jobs": job_info
            }
        else:
            return {"scheduler_running": False, "jobs": []}
    except Exception as e:
        logger.error(f"Error getting scheduler status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
