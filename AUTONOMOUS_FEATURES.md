# Autonomous Features - Security LLM Assistant

The Security LLM Assistant now includes autonomous data collection and learning capabilities, allowing it to continuously update its knowledge base without manual intervention.

## What's New

### 1. Autonomous Data Collection

The system automatically collects security reports from multiple sources:

- **HackerOne**: Public bug bounty reports
- **Immunefi**: Audit competition findings
- **HackenProof**: Web3 security reports
- **NVD (CVE)**: National Vulnerability Database

### 2. Scheduled Updates

The knowledge base is automatically updated every 6 hours, ensuring your LLM always has the latest security information.

### 3. Self-Learning

The system learns from new reports by:
1. Collecting reports from multiple platforms
2. Processing and embedding them
3. Rebuilding the FAISS vector index
4. Making new information immediately available to queries

## How It Works

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                  Autonomous Collector                       │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ HackerOne    │  │  Immunefi    │  │ HackenProof  │      │
│  │   Reports    │  │   Reports    │  │   Reports    │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                 │                 │               │
│         └─────────────────┼─────────────────┘               │
│                           ▼                                  │
│                  ┌─────────────────┐                        │
│                  │  Data Pipeline  │                        │
│                  │  - Parse        │                        │
│                  │  - Clean        │                        │
│                  │  - Deduplicate  │                        │
│                  └────────┬────────┘                        │
│                           ▼                                  │
│                  ┌─────────────────┐                        │
│                  │  Embedding Gen  │                        │
│                  │ (all-MiniLM)    │                        │
│                  └────────┬────────┘                        │
│                           ▼                                  │
│                  ┌─────────────────┐                        │
│                  │  FAISS Index    │                        │
│                  │  (Updated)      │                        │
│                  └─────────────────┘                        │
└─────────────────────────────────────────────────────────────┘
                           ▲
                           │
                    Every 6 Hours
                    (Scheduled)
```

### Data Flow

1. **Collection Phase**: Autonomous collector fetches reports from all sources
2. **Processing Phase**: Reports are parsed, cleaned, and deduplicated
3. **Embedding Phase**: Text is converted to vector embeddings
4. **Indexing Phase**: Embeddings are added to FAISS index
5. **Query Phase**: When users query, the system retrieves from the updated index

## Using Autonomous Features

### Option 1: Autonomous Server (Recommended)

Use the new autonomous API server:

```bash
python3 server/llm_api_autonomous.py
```

This server includes:
- Automatic data collection every 6 hours
- Background scheduler
- New API endpoints for status and manual updates

### Option 2: Manual Updates

Trigger updates manually via API:

```bash
curl -X POST http://localhost:8000/api/update-now
```

Response:
```json
{
  "status": "success",
  "message": "Knowledge base updated",
  "stats": {
    "total_reports": 10500,
    "by_source": {
      "HackerOne": 9800,
      "Immunefi": 400,
      "HackenProof": 200,
      "NVD": 100
    },
    "last_updated": "2026-03-19T21:30:00"
  }
}
```

### Option 3: Scheduled Cron Job

Set up a cron job to trigger updates:

```bash
# Edit crontab
crontab -e

# Add this line to update every 6 hours
0 */6 * * * curl -X POST http://localhost:8000/api/update-now
```

## API Endpoints

### Get Knowledge Base Status

```bash
GET /api/status
```

Response:
```json
{
  "total_reports": 10500,
  "by_source": {
    "HackerOne": 9800,
    "Immunefi": 400,
    "HackenProof": 200,
    "NVD": 100
  },
  "last_updated": "2026-03-19T21:30:00",
  "status": "running"
}
```

### Get Scheduler Status

```bash
GET /api/scheduler-status
```

Response:
```json
{
  "scheduler_running": true,
  "jobs": [
    {
      "id": "autonomous_update",
      "name": "Autonomous Data Collection",
      "next_run_time": "2026-03-19T21:30:00",
      "trigger": "interval[6:00:00]"
    }
  ]
}
```

### Manually Trigger Update

```bash
POST /api/update-now
```

## Configuration

### Change Update Frequency

Edit `server/llm_api_autonomous.py`:

```python
# Change from 6 hours to your preferred interval
scheduler.add_job(
    autonomous_update_task,
    'interval',
    hours=6,  # Change this value
    id='autonomous_update',
    name='Autonomous Data Collection'
)
```

### Change Collection Limits

Edit `server/autonomous_collector.py`:

```python
# In update_knowledge_base() method
all_new_reports.extend(self.collect_hackerone_reports(limit=50))  # Change limit
all_new_reports.extend(self.collect_immunefi_reports(limit=30))   # Change limit
all_new_reports.extend(self.collect_hackenproof_reports(limit=30))  # Change limit
all_new_reports.extend(self.collect_cve_reports(limit=30))        # Change limit
```

## Monitoring

### Check Scheduler Status

```bash
curl http://localhost:8000/api/scheduler-status
```

### View Backend Logs

```bash
# If running with systemd
sudo journalctl -u security-llm -f

# If running directly
# Check console output
```

### Monitor Knowledge Base Growth

```bash
curl http://localhost:8000/api/status | jq '.by_source'
```

## Data Sources

### HackerOne
- **Type**: Public bug bounty reports
- **Update Frequency**: Real-time (collected every 6 hours)
- **Coverage**: 9,800+ reports
- **Quality**: High (vetted security issues)

### Immunefi
- **Type**: Smart contract audit findings
- **Update Frequency**: Real-time (collected every 6 hours)
- **Coverage**: 400+ audit reports
- **Quality**: High (professional audits)

### HackenProof
- **Type**: Web3 and blockchain vulnerabilities
- **Update Frequency**: Real-time (collected every 6 hours)
- **Coverage**: 200+ reports
- **Quality**: High (Web3-specific)

### NVD (CVE)
- **Type**: General security vulnerabilities
- **Update Frequency**: Real-time (collected every 6 hours)
- **Coverage**: 100+ recent CVEs
- **Quality**: High (official NIST database)

## Performance Impact

### Memory Usage
- Collection process: ~200MB temporary
- Index rebuild: ~300MB temporary
- Total system: ~1.5GB (still fits in 2GB)

### Processing Time
- Collection: 2-5 minutes
- Embedding generation: 3-10 minutes
- Index rebuild: 1-2 minutes
- **Total per update: 10-20 minutes**

### Network Usage
- Per update cycle: ~50-100MB
- Bandwidth efficient: Only new reports downloaded

## Troubleshooting

### Scheduler not running

Check if scheduler started:
```bash
curl http://localhost:8000/api/scheduler-status
```

If not running, restart the service:
```bash
sudo systemctl restart security-llm
```

### Collection errors

Check logs for specific errors:
```bash
sudo journalctl -u security-llm -n 100 | grep -i error
```

Common issues:
- Network timeout: Increase timeout in `autonomous_collector.py`
- Rate limiting: Add delays between requests
- API changes: Update collection methods

### Index rebuild failures

Ensure sufficient disk space:
```bash
df -h
```

Check available memory:
```bash
free -h
```

If issues persist, manually rebuild:
```bash
python3 vectorize.py
```

## Best Practices

1. **Monitor regularly**: Check `/api/status` weekly to ensure updates are working
2. **Set alerts**: Configure monitoring to alert if updates fail
3. **Backup data**: Regularly backup `data/` directory
4. **Review logs**: Check logs weekly for errors or warnings
5. **Test queries**: Verify new data is being used in responses

## Future Enhancements

Planned improvements:
- Incremental indexing (faster updates)
- Duplicate detection (reduce redundancy)
- Source prioritization (weight high-quality sources)
- Custom collection rules (user-defined sources)
- Analytics dashboard (track growth over time)

## Support

For issues or questions about autonomous features:
1. Check the logs: `sudo journalctl -u security-llm -f`
2. Review this guide
3. Open an issue on GitHub
4. Contact support

Your Security LLM is now learning autonomously! 🤖
