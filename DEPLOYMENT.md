# Deployment Guide - Security LLM Assistant

This guide covers deploying the Security LLM Assistant to production using Vercel for the frontend and a self-hosted backend.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Vercel (Frontend)                       │
│  React 19 + TypeScript + Tailwind CSS                       │
│  https://security-llm.vercel.app                            │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTPS API Calls
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Your Server (Backend API)                      │
│  FastAPI + Llama 3.2 1B + FAISS                             │
│  https://api.yourdomain.com                                 │
│  Requirements: 2GB RAM, Python 3.11+                        │
└─────────────────────────────────────────────────────────────┘
```

## Step 1: Prepare Backend Server

### System Requirements
- **OS**: Ubuntu 22.04 LTS or similar
- **RAM**: 2GB minimum (3GB+ recommended)
- **CPU**: 2+ cores (4+ cores recommended for faster inference)
- **Disk**: 2GB free space
- **Network**: Public IP or domain name

### Install Dependencies

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Python and build tools
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev build-essential cmake

# Install other dependencies
sudo apt-get install -y git wget curl nginx certbot python3-certbot-nginx

# Create application directory
mkdir -p /var/www/security-llm
cd /var/www/security-llm
```

### Set Up Python Virtual Environment

```bash
# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
pip install fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python pydantic
```

### Copy Application Files

```bash
# From your local machine, copy the backend files
scp -r server/ data/ models/ user@your-server.com:/var/www/security-llm/

# Or if you have it in a git repository
cd /var/www/security-llm
git clone https://github.com/yourusername/security-llm-web.git .
```

### Verify Models and Data

```bash
# Check that models and data are present
ls -lh models/llama-3.2-1b-instruct-q4_k_m.gguf
ls -lh data/security_reports.index
ls -lh data/processed_reports.json
```

## Step 2: Set Up Systemd Service

Create a systemd service file to run the backend automatically:

```bash
sudo nano /etc/systemd/system/security-llm.service
```

Add the following content:

```ini
[Unit]
Description=Security LLM Backend API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/security-llm
Environment="PATH=/var/www/security-llm/venv/bin"
ExecStart=/var/www/security-llm/venv/bin/python3 /var/www/security-llm/server/llm_api.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable security-llm
sudo systemctl start security-llm

# Check status
sudo systemctl status security-llm

# View logs
sudo journalctl -u security-llm -f
```

## Step 3: Set Up Nginx Reverse Proxy

Create an Nginx configuration file:

```bash
sudo nano /etc/nginx/sites-available/security-llm-api
```

Add the following configuration:

```nginx
upstream security_llm_backend {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name api.yourdomain.com;

    client_max_body_size 10M;

    location / {
        proxy_pass http://security_llm_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
        proxy_connect_timeout 60s;
    }

    # Health check endpoint
    location /health {
        proxy_pass http://security_llm_backend;
        access_log off;
    }
}
```

Enable the site:

```bash
sudo ln -s /etc/nginx/sites-available/security-llm-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Step 4: Set Up SSL/TLS with Let's Encrypt

```bash
sudo certbot --nginx -d api.yourdomain.com
```

Follow the prompts to set up automatic HTTPS. Certbot will automatically update your Nginx configuration.

## Step 5: Deploy Frontend to Vercel

### 1. Push Code to GitHub

```bash
cd security-llm-web
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/yourusername/security-llm-web.git
git push -u origin main
```

### 2. Create Vercel Project

1. Go to [vercel.com](https://vercel.com)
2. Click "New Project"
3. Import your GitHub repository
4. Configure project settings:
   - **Framework**: Vite
   - **Build Command**: `pnpm build`
   - **Output Directory**: `dist`

### 3. Set Environment Variables

In Vercel project settings, add:

```
VITE_API_URL=https://api.yourdomain.com
```

### 4. Deploy

Click "Deploy" and wait for the build to complete. Your frontend will be available at `https://your-project.vercel.app`.

## Step 6: Test the Deployment

### Test Backend Health

```bash
curl https://api.yourdomain.com/health
```

Expected response:
```json
{"status":"ok","service":"Security LLM API"}
```

### Test Query Endpoint

```bash
curl -X POST https://api.yourdomain.com/api/query \
  -H "Content-Type: application/json" \
  -d '{"query":"What is reentrancy?"}'
```

### Test Frontend

Visit `https://your-project.vercel.app` in your browser. The frontend should connect to your backend and display the Security LLM interface.

## Monitoring and Maintenance

### Check Backend Status

```bash
# View recent logs
sudo journalctl -u security-llm -n 50

# View real-time logs
sudo journalctl -u security-llm -f

# Check if service is running
sudo systemctl status security-llm
```

### Monitor Resource Usage

```bash
# Check memory and CPU usage
top

# Check disk usage
df -h

# Monitor network connections
netstat -an | grep 8000
```

### Restart Backend

```bash
sudo systemctl restart security-llm
```

### Update Dependencies

```bash
cd /var/www/security-llm
source venv/bin/activate
pip install --upgrade fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python
sudo systemctl restart security-llm
```

## Troubleshooting

### Backend not responding

```bash
# Check if service is running
sudo systemctl status security-llm

# Restart the service
sudo systemctl restart security-llm

# Check logs for errors
sudo journalctl -u security-llm -n 100
```

### CORS errors

If you see CORS errors in the browser console, ensure that the backend has CORS enabled. Check `server/llm_api.py` and verify the CORS middleware is configured correctly.

### High memory usage

If the backend is using too much memory:

1. Reduce the context window in `server/llm_api.py`:
   ```python
   llm = Llama(model_path=model_path, n_ctx=1024, n_threads=4)  # Reduced from 2048
   ```

2. Restart the service:
   ```bash
   sudo systemctl restart security-llm
   ```

### Slow responses

If responses are slow:

1. Increase CPU threads in `server/llm_api.py`:
   ```python
   llm = Llama(model_path=model_path, n_ctx=2048, n_threads=8)  # Increase threads
   ```

2. Monitor CPU usage with `top` to ensure threads are being utilized

3. Consider upgrading to a server with more CPU cores

## Security Considerations

1. **Firewall**: Only allow HTTPS (port 443) and SSH (port 22) to your server
2. **SSL/TLS**: Always use HTTPS for API communication
3. **Rate Limiting**: Consider adding rate limiting to prevent abuse
4. **Authentication**: For production, consider adding API key authentication
5. **Backups**: Regularly backup your data and models
6. **Updates**: Keep your system and dependencies updated

## Scaling

For higher traffic, consider:

1. **Load Balancing**: Use multiple backend instances with a load balancer
2. **Caching**: Implement caching for frequently asked questions
3. **CDN**: Use a CDN for the frontend (Vercel already does this)
4. **Database**: Consider using a database instead of in-memory FAISS for persistence

## Support

For issues or questions, refer to the main README.md or open an issue on GitHub.
