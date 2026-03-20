# Security LLM Assistant - Web Interface

A specialized web-based interface for vulnerability assessment and Web3 auditing, powered by a lightweight LLM trained on HackerOne, Immunefi, and HackenProof reports. Optimized to run within a 2GB RAM environment.

## Features

- **Dark-Mode Cybersecurity Dashboard**: Professional interface designed for security professionals
- **RAG-Based LLM**: Retrieval-Augmented Generation using Llama 3.2 1B (quantized)
- **Knowledge Base**: 9,800+ HackerOne bug bounty reports indexed and searchable
- **Real-Time Analysis**: Query the LLM with context-aware responses
- **Source Attribution**: Every response includes relevant sources from the knowledge base
- **Responsive Design**: Works on desktop and mobile devices

## Architecture

### Frontend
- **Framework**: React 19 + TypeScript
- **Styling**: Tailwind CSS 4 + shadcn/ui
- **Deployment**: Vercel (static frontend)
- **API Communication**: Fetch API with error handling

### Backend
- **Framework**: FastAPI (Python)
- **LLM**: Llama 3.2 1B (GGUF quantized, ~800MB)
- **Embeddings**: all-MiniLM-L6-v2 (22MB)
- **Vector Database**: FAISS (in-memory)
- **Deployment**: Self-hosted (requires 2GB RAM minimum)

## Prerequisites

### For Local Development
- Node.js 22+ and pnpm
- Python 3.11+
- 2GB RAM minimum
- ~1.5GB disk space for models and data

### For Production
- Vercel account (frontend)
- Server with 2GB RAM (backend)
- Python 3.11+ installed on backend server

## Installation

### 1. Frontend Setup

```bash
cd security-llm-web
pnpm install
```

### 2. Backend Setup

```bash
# Install Python dependencies
pip3 install fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python

# Download the LLM model (if not already present)
mkdir -p models
wget -O models/llama-3.2-1b-instruct-q4_k_m.gguf \
  "https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf?download=true"

# Prepare the knowledge base (if not already present)
python3 ../ingest.py      # Download and process HackerOne reports
python3 ../vectorize.py   # Create FAISS index
```

## Development

### Local Development with Mock API

To test the frontend without the backend:

```bash
cd security-llm-web
pnpm dev
```

The frontend will run on `http://localhost:3000` with mock data.

### Full Stack Development

**Terminal 1 - Frontend:**
```bash
cd security-llm-web
pnpm dev
```

**Terminal 2 - Backend:**
```bash
cd security-llm-web
python3 server/llm_api.py
```

The backend will run on `http://localhost:8000`. The frontend will automatically detect and connect to it.

### Environment Variables

Create a `.env.local` file in the `security-llm-web` directory:

```env
VITE_API_URL=http://localhost:8000
```

For production (Vercel), set this in your Vercel project settings.

## Deployment

### Frontend Deployment (Vercel)

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/yourusername/security-llm-web.git
   git push -u origin main
   ```

2. **Deploy on Vercel**
   - Go to [vercel.com](https://vercel.com)
   - Click "New Project"
   - Import your GitHub repository
   - Set environment variables:
     - `VITE_API_URL`: Your backend server URL (e.g., `https://api.yourdomain.com`)
   - Deploy

### Backend Deployment

#### Option 1: Self-Hosted on Linux Server

1. **Copy files to server**
   ```bash
   scp -r security-llm-web user@server.com:/home/user/
   scp -r data/ models/ user@server.com:/home/user/security-llm-web/
   ```

2. **Install dependencies on server**
   ```bash
   ssh user@server.com
   cd security-llm-web
   pip3 install fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python
   ```

3. **Start the backend**
   ```bash
   python3 server/llm_api.py
   ```

4. **Use systemd to run as a service** (optional)
   ```bash
   sudo nano /etc/systemd/system/security-llm.service
   ```

   Add:
   ```ini
   [Unit]
   Description=Security LLM Backend
   After=network.target

   [Service]
   Type=simple
   User=www-data
   WorkingDirectory=/home/user/security-llm-web
   ExecStart=/usr/bin/python3 /home/user/security-llm-web/server/llm_api.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

   Then:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable security-llm
   sudo systemctl start security-llm
   ```

5. **Set up reverse proxy (Nginx)**
   ```nginx
   server {
       listen 80;
       server_name api.yourdomain.com;

       location / {
           proxy_pass http://localhost:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

#### Option 2: Docker (Recommended)

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server/ ./server/
COPY data/ ./data/
COPY models/ ./models/

EXPOSE 8000

CMD ["python3", "server/llm_api.py"]
```

Create `requirements.txt`:

```
fastapi==0.104.1
uvicorn==0.24.0
sentence-transformers==2.2.2
faiss-cpu==1.7.4
llama-cpp-python==0.2.11
pydantic==2.5.0
```

Build and run:

```bash
docker build -t security-llm-backend .
docker run -p 8000:8000 security-llm-backend
```

## API Endpoints

### Health Check
```
GET /health
```

### Query Endpoint
```
POST /api/query
Content-Type: application/json

{
  "query": "How to find reentrancy vulnerabilities in Solidity?"
}
```

Response:
```json
{
  "query": "How to find reentrancy vulnerabilities in Solidity?",
  "answer": "Reentrancy vulnerabilities occur when...",
  "sources": [
    {
      "title": "Reentrancy in Solidity Smart Contracts",
      "source": "HackerOne"
    }
  ]
}
```

### Status Endpoint
```
GET /api/status
```

## Performance Considerations

### Memory Usage
- **LLM Model**: ~800MB (Llama 3.2 1B quantized)
- **Embedding Model**: ~100MB
- **FAISS Index**: ~200MB
- **Runtime Overhead**: ~200-300MB
- **Total**: ~1.3GB (fits in 2GB RAM)

### Response Time
- **Query Processing**: 2-5 seconds (depends on CPU)
- **Network Latency**: 100-500ms (depends on connection)
- **Total**: 2-6 seconds per query

### Optimization Tips
- Use CPU with at least 4 cores for faster inference
- Increase `n_threads` in `llm_api.py` if you have more cores
- Consider using a larger model if you have more RAM available
- Cache frequently asked questions

## Troubleshooting

### Backend not connecting
- Ensure `VITE_API_URL` is set correctly in Vercel environment variables
- Check that backend server is running: `curl http://localhost:8000/health`
- Check CORS settings in `server/llm_api.py`

### Out of memory errors
- Reduce the context window: change `n_ctx=2048` to `n_ctx=1024` in `llm_api.py`
- Reduce the number of retrieved sources: change `k=3` to `k=2` in `retrieve_context()`
- Use a smaller model or increase available RAM

### Slow responses
- Increase `n_threads` in `llm_api.py` to match your CPU cores
- Reduce the maximum tokens: change `max_tokens=512` to `max_tokens=256`
- Use a faster embedding model or reduce the number of documents

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT

## Support

For issues, questions, or suggestions, please open an issue on GitHub.

## Disclaimer

This tool is for educational and authorized security testing purposes only. Always obtain proper authorization before conducting security assessments. The authors are not responsible for misuse of this tool.
