import os
import json
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, HTTPException, Request, Body
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import httpx
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "kimi/k2")

if not OPENROUTER_API_KEY:
    print("Warning: OPENROUTER_API_KEY is not set. Please set it in your environment or .env file.")

app = FastAPI(title="Verdant Aurelius UI/API", version="0.1.0")

# Serve static UI
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    model: Optional[str] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1024
    response_format: Optional[str] = None  # "json" | "text" | "markdown"


@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    if not os.path.exists(html_path):
        return HTMLResponse("<h1>UI not found</h1>")
    with open(html_path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/api/models")
async def list_models():
    # Require API key
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=401, detail="OpenRouter API key not configured")

    # Return cached models if fresh
    cache = getattr(app.state, "models_cache", None)
    now = time.time()
    if cache and (now - cache.get("ts", 0) < 300):
        return {"models": cache.get("data", [])}

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://verdant-aurelius.local",
        "X-Title": "Verdant Aurelius UI"
    }
    async with httpx.AsyncClient(base_url=OPENROUTER_BASE_URL, headers=headers, timeout=15.0) as client:
        try:
            r = await client.get("/models")
            r.raise_for_status()
            data = r.json()
            # Normalize minimal fields for UI
            models = []
            for m in data.get("data", []):
                models.append({
                    "id": m.get("id"),
                    "name": m.get("name"),
                    "description": m.get("description"),
                    "context_length": m.get("context_length"),
                    "pricing": m.get("pricing", {}),
                    "architecture": m.get("architecture", {}),
                    "capabilities": m.get("capabilities", {}),
                    "provider": m.get("provider", {}),
                })
            # Cache result
            app.state.models_cache = {"ts": now, "data": models}
            return {"models": models}
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again shortly.")
            raise HTTPException(status_code=e.response.status_code, detail=f"OpenRouter error: {e.response.text}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat_completion(req: ChatRequest):
    # Require API key
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=401, detail="OpenRouter API key not configured")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://verdant-aurelius.local",
        "X-Title": "Verdant Aurelius UI"
    }
    payload = {
        "model": req.model or DEFAULT_MODEL,
        "messages": req.messages,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
    }
    if req.response_format == "json":
        payload["response_format"] = {"type": "json_object"}

    async with httpx.AsyncClient(base_url=OPENROUTER_BASE_URL, headers=headers, timeout=30.0) as client:
        try:
            r = await client.post("/chat/completions", json=payload)
            r.raise_for_status()
            data = r.json()
            choices = data.get("choices")
            if not isinstance(choices, list) or not choices:
                raise HTTPException(status_code=502, detail="Invalid response structure from OpenRouter")
            choice = choices[0]
            content = choice.get("message", {}).get("content", "")
            usage = data.get("usage", {})
            return {
                "content": content,
                "usage": usage,
                "finish_reason": choice.get("finish_reason", "unknown")
            }
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise HTTPException(status_code=429, detail="Rate limit exceeded. Please slow down.")
            raise HTTPException(status_code=e.response.status_code, detail=f"OpenRouter error: {e.response.text}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


class CompareRequest(BaseModel):
    model_ids: List[str]


@app.post("/api/compare")
async def compare_models(req: CompareRequest, request: Request):
    # Require API key
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=401, detail="OpenRouter API key not configured")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://verdant-aurelius.local",
        "X-Title": "Verdant Aurelius UI"
    }
    async with httpx.AsyncClient(base_url=OPENROUTER_BASE_URL, headers=headers, timeout=15.0) as client:
        try:
            r = await client.get("/models")
            r.raise_for_status()
            data = r.json()
            index = {m.get("id"): m for m in data.get("data", [])}
            comparisons = []
            for mid in req.model_ids:
                m = index.get(mid)
                if m:
                    comparisons.append({
                        "id": m.get("id"),
                        "name": m.get("name"),
                        "context_length": m.get("context_length"),
                        "pricing": m.get("pricing", {}),
                        "capabilities": m.get("capabilities", {}),
                        "architecture": m.get("architecture", {}),
                    })
            return {"comparisons": comparisons}
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=f"OpenRouter error: {e.response.text}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/templates")
async def list_templates():
    """List Jinja2 XML templates metadata for prompt scaffolding"""
    import xml.etree.ElementTree as ET
    templates_dir = os.path.join(os.path.dirname(__file__), "..", "templates", "jinja2")
    if not os.path.isdir(templates_dir):
        raise HTTPException(status_code=404, detail="Templates directory not found")
    items = []
    for fname in os.listdir(templates_dir):
        if not fname.endswith(".xml"):
            continue
        fpath = os.path.join(templates_dir, fname)
        try:
            tree = ET.parse(fpath)
            root = tree.getroot()
            meta = root.find("metadata")
            name = meta.findtext("name") if meta is not None else fname
            desc = meta.findtext("description") if meta is not None else ""
            stage = meta.findtext("stage") if meta is not None else ""
            items.append({"file": fname, "name": name, "description": desc, "stage": stage})
        except Exception:
            items.append({"file": fname, "name": fname, "description": "", "stage": ""})
    return {"templates": items}


class RenderRequest(BaseModel):
    template_file: str
    variables: Dict[str, Any]


@app.post("/api/render")
async def render_template(req: RenderRequest):
    """Render a template to a scaffolded prompt snippet"""
    # For MVP: return selected variables and template metadata
    # Future: integrate full PromptOrchestrator
    templates_dir = os.path.join(os.path.dirname(__file__), "..", "templates", "jinja2")
    fpath = os.path.join(templates_dir, req.template_file)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Template not found")
    return {
        "template": req.template_file,
        "variables": req.variables,
        "rendered": "[MVP] Rendering via PromptOrchestrator will be integrated in next iteration."
    }


class ExportRequest(BaseModel):
    content: str
    format: str  # "text" | "html" | "json" | "markdown"


@app.post("/api/export")
async def export_content(req: ExportRequest):
    if req.format not in {"text", "html", "json", "markdown"}:
        raise HTTPException(status_code=400, detail="Unsupported export format")
    if req.format == "json":
        try:
            obj = json.loads(req.content)
            return JSONResponse(obj)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON content")
    elif req.format == "html":
        return HTMLResponse(req.content)
    elif req.format == "markdown":
        # Pass through; front-end can save .md
        return {"markdown": req.content}
    else:
        return {"text": req.content}


# Pipeline endpoints (MVP simulation)
class PipelineStartRequest(BaseModel):
    selected_model: Optional[str] = None
    data_sources: Dict[str, bool]  # {mcp: true, web: true, guardrails: true}
    foundation_files: List[str] = []

class PipelineStatusResponse(BaseModel):
    stages: List[Dict[str, Any]]
    progress: float
    started_at: float
    finished: bool

@app.post("/api/pipeline/start")
async def pipeline_start(req: PipelineStartRequest):
    if not OPENROUTER_API_KEY:
        raise HTTPException(status_code=401, detail="OpenRouter API key not configured")
    start_ts = time.time()
    # Initialize stage statuses
    stages = [
        {"id": "00", "name": "Foundation", "status": "pending"},
        {"id": "01", "name": "Market Understanding", "status": "pending"},
        {"id": "02", "name": "Product Detailing", "status": "pending"},
        {"id": "03", "name": "Compelling Copy", "status": "pending"},
        {"id": "04", "name": "Email Strategy", "status": "pending"},
        {"id": "05", "name": "Campaign Messaging", "status": "pending"},
        {"id": "06", "name": "Continual Interest", "status": "pending"},
    ]
    app.state.pipeline = {
        "started_at": start_ts,
        "stages": stages,
        "model": req.selected_model or DEFAULT_MODEL,
        "data_sources": req.data_sources,
        "foundation_files": req.foundation_files,
    }
    return {"ok": True, "started_at": start_ts}

@app.get("/api/pipeline/status")
async def pipeline_status():
    p = getattr(app.state, "pipeline", None)
    if not p:
        return {"stages": [], "progress": 0.0, "started_at": None, "finished": False}
    elapsed = time.time() - p["started_at"]
    # Simulate progression: each stage takes ~2s
    per_stage = 2.0
    completed = int(elapsed // per_stage)
    stages = p["stages"]
    for i, s in enumerate(stages):
        if i < completed:
            s["status"] = "completed"
        elif i == completed:
            s["status"] = "in_progress"
        else:
            s["status"] = "pending"
    progress = min(1.0, elapsed / (per_stage * len(stages)))
    finished = progress >= 1.0
    return {
        "stages": stages,
        "progress": progress,
        "started_at": p["started_at"],
        "finished": finished
    }

# Health endpoint
@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.get("/api/config")
async def config():
    return {"default_model": DEFAULT_MODEL, "api_key_set": bool(OPENROUTER_API_KEY)}

# Environment validation
REQUIRED_ENVS = [
    {"name": "OPENROUTER_API_KEY", "required": True},
    {"name": "OPENROUTER_BASE_URL", "required": False},
    {"name": "DEFAULT_MODEL", "required": False},
]

def validate_envs():
    present = []
    missing = []
    for item in REQUIRED_ENVS:
        val = os.getenv(item["name"]) or (DEFAULT_MODEL if item["name"]=="DEFAULT_MODEL" else None)
        if val:
            present.append(item["name"]) 
        else:
            if item["required"]:
                missing.append(item["name"]) 
    return {"present": present, "missing": missing}

@app.get("/api/env/validate")
async def env_validate():
    return validate_envs()

@app.on_event("startup")
async def on_startup():
    envs = validate_envs()
    if envs["missing"]:
        print("Environment validation warning: missing required envs:", ", ".join(envs["missing"]))
