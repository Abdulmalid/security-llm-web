# Quick Start Guide - Security LLM Assistant

Get the Security LLM Assistant up and running in minutes!

## Option 1: Local Development (Fastest)

### Prerequisites
- Node.js 22+ and pnpm
- Python 3.11+
- 2GB RAM

### Steps

1. **Install dependencies**
   ```bash
   cd security-llm-web
   pnpm install
   pip3 install fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python
   ```

2. **Start the frontend** (Terminal 1)
   ```bash
   pnpm dev
   ```
   Frontend runs at `http://localhost:3000`

3. **Start the backend** (Terminal 2)
   ```bash
   python3 server/llm_api.py
   ```
   Backend runs at `http://localhost:8000`

4. **Open your browser**
   - Visit `http://localhost:3000`
   - You should see the Security LLM interface
   - Try asking a question!

## Option 2: Production Deployment

### For Frontend (Vercel)

1. Push your code to GitHub
2. Go to [vercel.com](https://vercel.com)
3. Import your repository
4. Set `VITE_API_URL` to your backend URL
5. Deploy!

### For Backend (Self-Hosted)

Follow the detailed guide in `DEPLOYMENT.md`:

1. Prepare your server (Ubuntu 22.04 LTS, 2GB+ RAM)
2. Install dependencies
3. Copy application files
4. Set up systemd service
5. Configure Nginx reverse proxy
6. Set up SSL with Let's Encrypt

## Testing the API

### Health Check
```bash
curl http://localhost:8000/health
```

### Submit a Query
```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query":"What is a reentrancy vulnerability?"}'
```

## Common Issues

### "API Offline" message
- Make sure the backend is running: `python3 server/llm_api.py`
- Check that `VITE_API_URL` is set correctly
- Verify firewall allows connections to port 8000

### Out of Memory
- Reduce context window in `server/llm_api.py`: `n_ctx=1024`
- Reduce max tokens: `max_tokens=256`
- Close other applications

### Slow Responses
- Increase CPU threads: `n_threads=8` (match your CPU cores)
- Use a faster CPU or upgrade your server

## Next Steps

1. Read the full `README.md` for detailed documentation
2. Check `DEPLOYMENT.md` for production setup
3. Customize the frontend colors in `client/src/index.css`
4. Add more security reports to the knowledge base

## Support

- Issues? Check the README.md troubleshooting section
- Want to contribute? Submit a pull request on GitHub
- Need help? Open an issue on GitHub

Enjoy using Security LLM! 🔒
