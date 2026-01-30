# ChapelCrumb Project Accelerator Dashboard

A web dashboard to view and manage Project Accelerator projects, agents, and status.

## Run

```bash
# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn main:app --host 0.0.0.0 --port 8080

# Or
python main.py
```

## Endpoints

- `/` - API info
- `/ui` - Web dashboard
- `/api/projects` - List all projects
- `/api/projects/{name}` - Get project details
- `/api/stats` - Accelerator statistics

## Dashboard

The UI shows:
- Total project stats
- Active/completed/in-progress counts
- Project cards with status, prompt, GitHub repo
- Auto-refreshes every 30 seconds
