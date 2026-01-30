from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import json
import os
from pathlib import Path
import subprocess

app = FastAPI(title="ChapelCrumb Project Accelerator Dashboard")

# Constants
PROJECTS_DIR = Path("/root/projects")
STATE_DIR = Path("/root/.chapelcrumb/state")

def load_state(project_name: str) -> Optional[dict]:
    """Load project state from JSON file"""
    state_file = STATE_DIR / f"{project_name}.json"
    if state_file.exists():
        with open(state_file) as f:
            return json.load(f)
    return None

def load_chapelcrumb_config(project_path: Path) -> Optional[dict]:
    """Load .chapelcrumb.json from project"""
    config_file = project_path / ".chapelcrumb.json"
    if config_file.exists():
        with open(config_file) as f:
            return json.load(f)
    return None

def list_projects() -> List[dict]:
    """List all projects with their status"""
    projects = []
    
    # Check active projects
    if (PROJECTS_DIR / "active").exists():
        for project_dir in (PROJECTS_DIR / "active").iterdir():
            if project_dir.is_dir():
                project_name = project_dir.name
                state = load_state(project_name)
                config = load_chapelcrumb_config(project_dir)
                
                project_info = {
                    "name": project_name,
                    "location": "active",
                    "status": state.get("status", "unknown") if state else "unknown",
                    "created": state.get("created") if state else None,
                    "github_repo": state.get("github_repo") if state else None,
                    "prompt": config.get("prompt") if config else None,
                }
                projects.append(project_info)
    
    # Check archived projects
    if (PROJECTS_DIR / "archive").exists():
        for project_dir in (PROJECTS_DIR / "archive").iterdir():
            if project_dir.is_dir():
                project_name = project_dir.name
                state = load_state(project_name)
                
                project_info = {
                    "name": project_name,
                    "location": "archive",
                    "status": "archived",
                    "created": state.get("created") if state else None,
                    "github_repo": state.get("github_repo") if state else None,
                }
                projects.append(project_info)
    
    return sorted(projects, key=lambda x: x.get("created", ""), reverse=True)

@app.get("/")
async def root():
    return {"message": "ChapelCrumb Project Accelerator Dashboard", "version": "0.1.0"}

@app.get("/api/projects")
async def get_projects():
    """Get list of all projects"""
    return {"projects": list_projects()}

@app.get("/api/projects/{project_name}")
async def get_project(project_name: str):
    """Get details of a specific project"""
    state = load_state(project_name)
    if not state:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Find project directory
    project_path = None
    for location in ["active", "archive"]:
        path = PROJECTS_DIR / location / project_name
        if path.exists():
            project_path = path
            break
    
    if project_path:
        config = load_chapelcrumb_config(project_path)
        # List files in project
        files = [f.name for f in project_path.iterdir() if f.is_file()]
        dirs = [d.name for d in project_path.iterdir() if d.is_dir() and d.name != ".git"]
        
        return {
            "state": state,
            "config": config,
            "files": files,
            "directories": dirs,
            "path": str(project_path)
        }
    
    return {"state": state}

@app.get("/api/stats")
async def get_stats():
    """Get accelerator statistics"""
    projects = list_projects()
    active = [p for p in projects if p["location"] == "active"]
    archived = [p for p in projects if p["location"] == "archive"]
    completed = [p for p in active if p.get("status") == "completed"]
    
    return {
        "total": len(projects),
        "active": len(active),
        "archived": len(archived),
        "completed": len(completed),
        "in_progress": len(active) - len(completed)
    }

@app.post("/api/projects/{project_name}/refresh")
async def refresh_project(project_name: str):
    """Refresh project state from disk"""
    return await get_project(project_name)

# Serve static files
static_path = Path(__file__).parent / "static"
if static_path.exists():
    app.mount("/dashboard", StaticFiles(directory=str(static_path)), name="static")

@app.get("/ui", response_class=HTMLResponse)
async def dashboard_ui():
    """Simple HTML dashboard"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>ChapelCrumb Accelerator</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { 
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #0d1117;
                color: #c9d1d9;
                line-height: 1.6;
            }
            .container { max-width: 1200px; margin: 0 auto; padding: 2rem; }
            header { 
                border-bottom: 1px solid #30363d; 
                padding-bottom: 1rem; 
                margin-bottom: 2rem;
            }
            h1 { color: #58a6ff; }
            .stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1rem;
                margin-bottom: 2rem;
            }
            .stat-card {
                background: #161b22;
                border: 1px solid #30363d;
                border-radius: 8px;
                padding: 1rem;
                text-align: center;
            }
            .stat-value { font-size: 2rem; font-weight: bold; color: #58a6ff; }
            .stat-label { color: #8b949e; font-size: 0.875rem; }
            .project-list { display: grid; gap: 1rem; }
            .project-card {
                background: #161b22;
                border: 1px solid #30363d;
                border-radius: 8px;
                padding: 1rem;
            }
            .project-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 0.5rem;
            }
            .project-name { font-size: 1.25rem; font-weight: 600; color: #fff; }
            .status {
                padding: 0.25rem 0.75rem;
                border-radius: 9999px;
                font-size: 0.75rem;
                text-transform: uppercase;
            }
            .status-bootstrapped { background: #1f6feb33; color: #58a6ff; }
            .status-completed { background: #23863633; color: #3fb950; }
            .status-running { background: #9e6a0333; color: #d29922; }
            .status-archived { background: #6e768166; color: #8b949e; }
            .project-prompt { color: #8b949e; font-size: 0.875rem; margin-top: 0.5rem; }
            .project-meta { 
                display: flex; 
                gap: 1rem; 
                margin-top: 0.75rem;
                font-size: 0.75rem;
                color: #6e7681;
            }
            .loading { text-align: center; padding: 2rem; color: #8b949e; }
            .error { 
                background: #da363333; 
                border: 1px solid #da3633; 
                color: #f85149;
                padding: 1rem;
                border-radius: 8px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1>ChapelCrumb Project Accelerator</h1>
                <p>AI-powered project orchestration</p>
            </header>
            
            <div class="stats" id="stats">
                <div class="loading">Loading stats...</div>
            </div>
            
            <h2 style="margin-bottom: 1rem;">Projects</h2>
            <div class="project-list" id="projects">
                <div class="loading">Loading projects...</div>
            </div>
        </div>
        
        <script>
            async function fetchStats() {
                try {
                    const res = await fetch('/api/stats');
                    const data = await res.json();
                    document.getElementById('stats').innerHTML = `
                        <div class="stat-card">
                            <div class="stat-value">${data.total}</div>
                            <div class="stat-label">Total Projects</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${data.active}</div>
                            <div class="stat-label">Active</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${data.completed}</div>
                            <div class="stat-label">Completed</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${data.in_progress}</div>
                            <div class="stat-label">In Progress</div>
                        </div>
                    `;
                } catch (err) {
                    document.getElementById('stats').innerHTML = 
                        `<div class="error">Failed to load stats: ${err.message}</div>`;
                }
            }
            
            async function fetchProjects() {
                try {
                    const res = await fetch('/api/projects');
                    const data = await res.json();
                    const container = document.getElementById('projects');
                    
                    if (data.projects.length === 0) {
                        container.innerHTML = '<div class="loading">No projects yet</div>';
                        return;
                    }
                    
                    container.innerHTML = data.projects.map(p => `
                        <div class="project-card">
                            <div class="project-header">
                                <div class="project-name">${p.name}</div>
                                <span class="status status-${p.status}">${p.status}</span>
                            </div>
                            ${p.prompt ? `<div class="project-prompt">${p.prompt}</div>` : ''}
                            <div class="project-meta">
                                <span>${p.location}</span>
                                ${p.github_repo ? `<span>GitHub: ${p.github_repo}</span>` : ''}
                                ${p.created ? `<span>${new Date(p.created).toLocaleDateString()}</span>` : ''}
                            </div>
                        </div>
                    `).join('');
                } catch (err) {
                    document.getElementById('projects').innerHTML = 
                        `<div class="error">Failed to load projects: ${err.message}</div>`;
                }
            }
            
            // Load data
            fetchStats();
            fetchProjects();
            
            // Refresh every 30 seconds
            setInterval(() => {
                fetchStats();
                fetchProjects();
            }, 30000);
        </script>
    </body>
    </html>
    """
    return html

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
