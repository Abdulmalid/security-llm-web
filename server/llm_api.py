"""
FastAPI server for Security LLM Assistant
Serves the RAG-based security LLM as an HTTP API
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

# Add parent directory to path to import query module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI(title="Security LLM API", version="1.0.0")

# Enable CORS for frontend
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

# Global variables for model and index
embedding_model = None
faiss_index = None
data = None
llm = None

def load_models():
    """Load all required models and data"""
    global embedding_model, faiss_index, data, llm
    
    print("Loading embedding model...")
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    
    print("Loading FAISS index...")
    faiss_index = faiss.read_index("data/security_reports.index")
    
    print("Loading processed data...")
    with open("data/processed_reports.json", "r") as f:
        data = json.load(f)
    
    print("Loading LLM model...")
    model_path = "models/llama-3.2-1b-instruct-q4_k_m.gguf"
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model not found at {model_path}")
    llm = Llama(model_path=model_path, n_ctx=2048, n_threads=4)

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

@app.on_event("startup")
async def startup_event():
    """Load models on startup"""
    try:
        load_models()
        print("Models loaded successfully")
    except Exception as e:
        print(f"Error loading models: {e}")
        raise

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "Security LLM API"}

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
        print(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
async def status_endpoint():
    """Get system status"""
    return {
        "status": "running",
        "models_loaded": llm is not None,
        "index_loaded": faiss_index is not None,
        "data_loaded": data is not None,
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
