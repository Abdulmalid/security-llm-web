# Complete Guide: Deploy Security LLM to Vercel + Backend

This guide walks you through deploying the Security LLM Assistant frontend to Vercel and the backend to a self-hosted server.

## Part 1: Push Project to GitHub

### Step 1: Initialize Git Repository

```bash
cd security-llm-web
git init
git add .
git commit -m "Initial commit: Security LLM Assistant with React frontend and FastAPI backend"
```

### Step 2: Create GitHub Repository

1. Go to [github.com/new](https://github.com/new)
2. Repository name: `security-llm-web`
3. Description: "AI-powered vulnerability assessment and Web3 auditing tool"
4. Choose **Public** or **Private** (your preference)
5. Click "Create repository"

### Step 3: Push to GitHub

```bash
git remote add origin https://github.com/YOUR_USERNAME/security-llm-web.git
git branch -M main
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username.

## Part 2: Deploy Frontend to Vercel

### Step 1: Connect GitHub to Vercel

1. Go to [vercel.com](https://vercel.com)
2. Click "Sign Up" or "Log In"
3. Choose "Continue with GitHub"
4. Authorize Vercel to access your GitHub account

### Step 2: Import Project

1. Click "New Project" in the Vercel dashboard
2. Click "Import Git Repository"
3. Find and select `security-llm-web` from your repositories
4. Click "Import"

### Step 3: Configure Build Settings

Vercel should auto-detect the settings, but verify:

| Setting | Value |
| --- | --- |
| **Framework** | Vite |
| **Build Command** | `pnpm build` |
| **Output Directory** | `dist` |
| **Install Command** | `pnpm install` |
| **Development Command** | `pnpm dev` |

### Step 4: Set Environment Variables

1. Click "Environment Variables"
2. Add the following variable:

| Name | Value |
| --- | --- |
| `VITE_API_URL` | `https://api.yourdomain.com` |

Replace `api.yourdomain.com` with your backend server URL (you'll set this up in Part 3).

### Step 5: Deploy

1. Click "Deploy"
2. Wait for the build to complete (usually 2-3 minutes)
3. Once complete, you'll see a success message with your Vercel URL
4. Your frontend is now live! 🎉

**Your frontend URL will be:** `https://security-llm-web.vercel.app` (or custom domain if configured)

### Step 6: Custom Domain (Optional)

To use your own domain:

1. In Vercel dashboard, go to "Settings" → "Domains"
2. Add your custom domain
3. Follow the DNS configuration instructions
4. Wait for DNS to propagate (usually 24-48 hours)

## Part 3: Deploy Backend to Server

### Prerequisites

- A Linux server (Ubuntu 22.04 LTS recommended)
- 2GB+ RAM
- Public IP or domain name
- SSH access to your server

### Step 1: Set Up Server

SSH into your server:

```bash
ssh user@your-server.com
```

Install dependencies:

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y python3.11 python3.11-venv build-essential cmake git nginx certbot python3-certbot-nginx
```

### Step 2: Clone Project

```bash
cd /var/www
sudo git clone https://github.com/YOUR_USERNAME/security-llm-web.git
sudo chown -R $USER:$USER security-llm-web
cd security-llm-web
```

### Step 3: Set Up Python Environment

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python pydantic
```

### Step 4: Download Model and Prepare Data

```bash
chmod +x setup-backend.sh
./setup-backend.sh
```

This script will:
- Download the Llama 3.2 1B model (~800MB)
- Download and process HackerOne reports
- Create the FAISS vector index

### Step 5: Create Systemd Service

Create the service file:

```bash
sudo nano /etc/systemd/system/security-llm.service
```

Add this content:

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

Save and exit (Ctrl+X, then Y, then Enter).

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable security-llm
sudo systemctl start security-llm
sudo systemctl status security-llm
```

### Step 6: Configure Nginx Reverse Proxy

Create Nginx configuration:

```bash
sudo nano /etc/nginx/sites-available/security-llm-api
```

Add this content:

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

    location /health {
        proxy_pass http://security_llm_backend;
        access_log off;
    }
}
```

Replace `api.yourdomain.com` with your domain.

Enable the site:

```bash
sudo ln -s /etc/nginx/sites-available/security-llm-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Step 7: Set Up HTTPS with Let's Encrypt

```bash
sudo certbot --nginx -d api.yourdomain.com
```

Follow the prompts. Certbot will automatically configure HTTPS.

### Step 8: Verify Backend is Running

```bash
curl https://api.yourdomain.com/health
```

You should see:

```json
{"status":"ok","service":"Security LLM API"}
```

## Part 4: Connect Frontend to Backend

### Step 1: Update Vercel Environment Variable

1. Go to your Vercel project dashboard
2. Click "Settings" → "Environment Variables"
3. Update `VITE_API_URL` to your backend URL: `https://api.yourdomain.com`
4. Click "Save"

### Step 2: Trigger Redeployment

1. Go to "Deployments"
2. Click the three dots on the latest deployment
3. Click "Redeploy"
4. Wait for the build to complete

### Step 3: Test the Connection

1. Visit your Vercel URL: `https://security-llm-web.vercel.app`
2. You should see a green "Connected" badge in the header
3. Try submitting a query
4. If successful, you'll see the LLM response!

## Part 5: Monitoring and Maintenance

### Check Backend Status

```bash
sudo systemctl status security-llm
sudo journalctl -u security-llm -f  # View live logs
```

### Update Backend Code

When you push changes to GitHub:

```bash
cd /var/www/security-llm
git pull origin main
sudo systemctl restart security-llm
```

### Update Frontend

Vercel automatically redeploys when you push to GitHub. Just push your changes:

```bash
git add .
git commit -m "Your commit message"
git push origin main
```

### Monitor Resource Usage

```bash
top                    # CPU and memory usage
df -h                  # Disk usage
netstat -an | grep 8000  # Check if backend is listening
```

## Troubleshooting

### Frontend shows "API Offline"

1. Check backend is running: `sudo systemctl status security-llm`
2. Verify Nginx is running: `sudo systemctl status nginx`
3. Check firewall allows port 443: `sudo ufw status`
4. Test health endpoint: `curl https://api.yourdomain.com/health`

### Backend crashes on startup

1. Check logs: `sudo journalctl -u security-llm -n 50`
2. Verify model file exists: `ls -lh models/llama-3.2-1b-instruct-q4_k_m.gguf`
3. Check available memory: `free -h`
4. Restart service: `sudo systemctl restart security-llm`

### Slow responses

1. Increase CPU threads in `server/llm_api.py`: `n_threads=8`
2. Reduce context window: `n_ctx=1024`
3. Restart backend: `sudo systemctl restart security-llm`

### CORS errors

Ensure backend has CORS enabled. Check `server/llm_api.py` has:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Summary

| Component | Location | Status |
| --- | --- | --- |
| **Frontend** | Vercel | Deployed at `https://security-llm-web.vercel.app` |
| **Backend** | Your Server | Running at `https://api.yourdomain.com` |
| **Code** | GitHub | Repository at `https://github.com/YOUR_USERNAME/security-llm-web` |

Your Security LLM Assistant is now live and ready to use! 🚀
