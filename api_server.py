"""
NexaAI Dashboard API Server - Extended
Features: SQLite Auth, Project Management, 10-second user feedback loop.
"""
from __future__ import annotations
import asyncio, json, os, sqlite3, shutil, time, traceback, hashlib
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

load_dotenv()

# ── Import agents ────────────────────────────────────────────
from agents.feature_extractor import extract_features, extract_features_from_url
from agents.code_generator import (
    generate_page, generate_layout, generate_tailwind_config,
    save_page, save_globals_css,
)
from agents.visual_reviewer import take_screenshot, review_without_reference

# ── App & State ──────────────────────────────────────────────
app = FastAPI(title="NexaAI Extended API", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "website-output")
APP_DIR = os.path.join(OUT, "app")
PROJECTS_DIR = os.path.join(BASE, "projects")
os.makedirs(PROJECTS_DIR, exist_ok=True)

# Mount static files so frontend can view screenshots
app.mount("/api/static", StaticFiles(directory=PROJECTS_DIR), name="static")

# Shared state for SSE and Pipeline
events: list[dict] = []
active_feedbacks: dict[int, str] = {}  # { project_id: "feedback text" }

# Pipeline lock (to keep things simple, 1 generation at a time per server)
is_running = False
current_project_id: Optional[int] = None

# ── Database Setup ───────────────────────────────────────────
DB_PATH = os.path.join(BASE, "database.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE, password_hash TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS projects
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT, 
                  requirement TEXT, reference_url TEXT, status TEXT, created_at TEXT)''')
    conn.commit()
    conn.close()

init_db()

def _hash_pass(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# ── Models ───────────────────────────────────────────────────
class SignupReq(BaseModel):
    email: str
    password: str

class LoginReq(BaseModel):
    email: str
    password: str

class GenerateReq(BaseModel):
    user_id: int
    name: str
    requirement: str
    reference_url: str = ""
    max_iterations: int = 3
    threshold: int = 65

class FeedbackReq(BaseModel):
    project_id: int
    feedback: str

# ── Helpers ──────────────────────────────────────────────────
def _emit(event_type: str, project_id: int, **kwargs):
    evt = {"type": event_type, "project_id": project_id, "timestamp": datetime.now().isoformat(), **kwargs}
    events.append(evt)
    if len(events) > 2000:
        events.pop(0) # prevent memory leak

DEFAULT_FEATURES = {
    "color_palette": {
        "primary": "#6366f1", "secondary": "#8b5cf6", "accent": "#06b6d4",
        "background": "#0a0a0f", "surface": "#111827", "text": "#f9fafb", "muted": "#6b7280"
    },
    "typography": {"heading_font": "Syne", "body_font": "Inter", "heading_weight": "700", "font_scale": "comfortable"},
    "layout": {"type": "single-column", "max_width": "1280px", "section_spacing": "large"},
    "components": ["navbar", "hero", "features", "testimonials", "pricing", "cta", "footer"],
    "animations": {"style": "smooth", "effects": ["fade-in", "slide-up", "stagger"]},
    "aesthetic": {"theme": "dark", "mood": "premium modern technical AI startup", "special_effects": ["gradient-mesh", "blur-backdrop"]},
}

PREVIEW_DIR = os.path.join(APP_DIR, "preview")
os.makedirs(PREVIEW_DIR, exist_ok=True)

PAGES = {
    "landing": "app/preview/page.tsx",
    "about": "app/preview/about/page.tsx",
    "services": "app/preview/services/page.tsx",
    "contact": "app/preview/contact/page.tsx",
}

DEV_URL = os.getenv("DEV_SERVER_URL", "http://localhost:3000")
PAGE_URLS = {
    "landing": DEV_URL + "/preview",
    "about": DEV_URL + "/preview/about",
    "services": DEV_URL + "/preview/services",
    "contact": DEV_URL + "/preview/contact",
}

def update_proj_status(p_id: int, status: str):
    conn = sqlite3.connect(DB_PATH)
    conn.cursor().execute("UPDATE projects SET status = ? WHERE id = ?", (status, p_id))
    conn.commit()
    conn.close()

# ── Pipeline (Background Thread) ─────────────────────────────
def _run_pipeline(req: GenerateReq, project_id: int):
    global is_running, current_project_id
    is_running = True
    current_project_id = project_id
    events.clear()
    
    report = {"pages": {}, "started": datetime.now().isoformat()}
    update_proj_status(project_id, "running")
    proj_dir = os.path.join(PROJECTS_DIR, str(project_id))
    os.makedirs(proj_dir, exist_ok=True)
    active_feedbacks[project_id] = None # Clear feedback channel

    try:
        # Step 1: Features
        _emit("step", project_id, message="Extracting design features...")
        if req.reference_url:
            _emit("step", project_id, message=f"Analyzing reference: {req.reference_url}")
            features = extract_features_from_url(req.reference_url, req.requirement)
        else:
            features = dict(DEFAULT_FEATURES)
        features["user_requirement_notes"] = req.requirement
        _emit("features", project_id, message="Features extracted", features=_safe_json(features))

        # Step 2: Globals (save to preview dir, not root app dir)
        _emit("step", project_id, message="Generating globals.css...")
        save_globals_css(PREVIEW_DIR, features)
        _emit("step", project_id, message="globals.css saved")

        # Step 3: Loop Pages
        for page_key, rel_path in PAGES.items():
            filepath = os.path.join(OUT, rel_path)
            _emit("page_start", project_id, page=page_key, iteration=1, total_iterations=req.max_iterations)

            feedback = None
            page_report = {"iterations": [], "final_score": 0, "approved": False}

            for iteration in range(1, req.max_iterations + 1):
                _emit("generating", project_id, page=page_key, iteration=iteration, message=f"Generating {page_key} page...")

                # Code
                last_emit = [0]
                def handle_chunk(content_so_far: str):
                    if not is_running:
                        raise Exception("Generation cancelled by user")
                    now = time.time()
                    if now - last_emit[0] > 1.0:
                        last_emit[0] = now
                        _emit("generating_progress", project_id, page=page_key, iteration=iteration, chars=len(content_so_far), message=f"LLM writing code... ({len(content_so_far)} chars)")

                code = generate_page(features, page_key, feedback, on_chunk=handle_chunk)
                save_page(code, filepath)
                _emit("code_generated", project_id, page=page_key, iteration=iteration, chars=len(code))

                # Screenshot
                # Save screenshot to the static project folder so frontend can load it
                img_filename = f"screenshot_{page_key}_iter{iteration}.png"
                screenshot_path = os.path.join(proj_dir, img_filename)
                
                _emit("screenshot", project_id, page=page_key, iteration=iteration, message="Taking screenshot...")
                try:
                    take_screenshot(PAGE_URLS[page_key], screenshot_path)
                except Exception as e:
                    _emit("error", project_id, page=page_key, message=f"Screenshot failed: {str(e)[:100]}")
                    page_report["iterations"].append({"iteration": iteration, "score": 0, "error": str(e)[:200]})
                    continue
                
                img_url = f"/api/static/{project_id}/{img_filename}"
                _emit("screenshot_taken", project_id, page=page_key, screenshot_url=img_url)

                # Review
                _emit("reviewing", project_id, page=page_key, iteration=iteration, message="AI reviewing screenshot...")
                review = review_without_reference(screenshot_path, features)

                score = review.get("similarity_score", 0)
                approved = review.get("is_similar_enough", False)
                improvements = review.get("improvements_needed", [])

                page_report["iterations"].append({
                    "iteration": iteration, "score": score, "approved": approved,
                    "improvements": improvements, "screenshot": img_url
                })

                _emit("review", project_id, page=page_key, iteration=iteration, score=score, 
                      approved=approved, breakdown=review.get("breakdown", {}), improvements=improvements,
                      screenshot_url=img_url)

                if approved:
                    page_report["final_score"] = score
                    page_report["approved"] = True
                    _emit("page_approved", project_id, page=page_key, score=score, iteration=iteration)
                    break
                else:
                    # WAIT FOR USER FEEDBACK (10 seconds)
                    active_feedbacks[project_id] = None
                    _emit("waiting_feedback", project_id, page=page_key, iteration=iteration,
                          message=f"Score {score} < {req.threshold}. Pausing 10s for user feedback...",
                          screenshot_url=img_url)
                    
                    feedback = improvements
                    for _ in range(20): # 20 * 0.5s = 10 seconds
                        time.sleep(0.5)
                        if active_feedbacks.get(project_id):
                            user_msg = active_feedbacks[project_id]
                            feedback.append(f"CRITICAL USER FEEDBACK: {user_msg}")
                            _emit("step", project_id, message="User feedback received! Injecting into next prompt.")
                            break
                    
                    _emit("retrying", project_id, page=page_key, iteration=iteration, message="Continuing to next iteration...")

            if not page_report["approved"]:
                page_report["final_score"] = page_report["iterations"][-1]["score"] if page_report["iterations"] else 0
                _emit("page_done", project_id, page=page_key, score=page_report["final_score"], message="Max iterations reached")

            report["pages"][page_key] = page_report

        # Done - Save files
        report["finished"] = datetime.now().isoformat()
        
        # Sync generated files to project dir so user can download them later
        dest_app = os.path.join(proj_dir, "app")
        if os.path.exists(dest_app): shutil.rmtree(dest_app)
        shutil.copytree(PREVIEW_DIR, dest_app)
        
        with open(os.path.join(proj_dir, "report.json"), "w") as f:
            json.dump(report, f, indent=2)

        update_proj_status(project_id, "completed")
        _emit("done", project_id, message="All pages generated!", report=report)

    except Exception as e:
        if str(e) == "Generation cancelled by user":
            update_proj_status(project_id, "cancelled")
            _emit("error", project_id, message="Generation safely aborted.")
        else:
            update_proj_status(project_id, "error")
            _emit("error", project_id, message=f"Pipeline error: {str(e)[:300]}")
    finally:
        is_running = False
        current_project_id = None

def _safe_json(obj):
    try: json.dumps(obj); return obj
    except: return str(obj)

# ── Endpoints: Auth ──────────────────────────────────────────
@app.post("/api/signup")
def signup(req: SignupReq):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (req.email, _hash_pass(req.password)))
        user_id = c.lastrowid
        conn.commit()
        return {"id": user_id, "email": req.email}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")
    finally:
        conn.close()

@app.post("/api/login")
def login(req: LoginReq):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, email FROM users WHERE email=? AND password_hash=?", (req.email, _hash_pass(req.password)))
    user = c.fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"id": user[0], "email": user[1]}

# ── Endpoints: Projects ──────────────────────────────────────
@app.get("/api/projects")
def get_projects(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM projects WHERE user_id=? ORDER BY id DESC", (user_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

@app.delete("/api/projects/{p_id}")
def delete_project(p_id: int):
    conn = sqlite3.connect(DB_PATH)
    conn.cursor().execute("DELETE FROM projects WHERE id=?", (p_id,))
    conn.commit()
    conn.close()
    
    # Delete folder
    proj_dir = os.path.join(PROJECTS_DIR, str(p_id))
    if os.path.exists(proj_dir):
        shutil.rmtree(proj_dir)
        
    return {"status": "deleted"}

@app.get("/api/projects/{p_id}/download")
def download_project(p_id: int):
    proj_dir = os.path.join(PROJECTS_DIR, str(p_id))
    app_dir = os.path.join(proj_dir, "app")
    if not os.path.exists(app_dir):
        raise HTTPException(status_code=404, detail="Code not generated yet")
    
    zip_path = os.path.join(proj_dir, "website_code")
    shutil.make_archive(zip_path, 'zip', proj_dir, "app")
    return FileResponse(path=zip_path+".zip", filename=f"project_{p_id}_code.zip", media_type="application/zip")

# ── Endpoints: Pipeline ──────────────────────────────────────
@app.post("/api/generate")
async def start_generation(req: GenerateReq, bg: BackgroundTasks):
    global is_running
    if is_running:
        return JSONResponse({"error": "A generation is already in progress across the server"}, status_code=409)
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO projects (user_id, name, requirement, reference_url, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
              (req.user_id, req.name, req.requirement, req.reference_url, "pending", datetime.now().isoformat()))
    project_id = c.lastrowid
    conn.commit()
    conn.close()

    bg.add_task(lambda: _run_pipeline(req, project_id))
    return {"status": "started", "project_id": project_id}

@app.post("/api/projects/{p_id}/feedback")
def submit_feedback(p_id: int, req: FeedbackReq):
    active_feedbacks[p_id] = req.feedback
    return {"status": "feedback_received"}

@app.post("/api/projects/{p_id}/cancel")
def cancel_generation(p_id: int):
    global is_running, current_project_id
    if current_project_id == p_id and is_running:
        is_running = False
        update_proj_status(p_id, "cancelled")
        _emit("error", p_id, message="Generation cancelled by user.")
        return {"status": "cancelled"}
    return {"status": "not_running"}

@app.get("/api/status")
async def stream_status(project_id: int):
    async def event_stream():
        sent = 0
        while True:
            while sent < len(events):
                evt = events[sent]
                # Only yield events for this project or global system ends
                if evt.get("project_id") == project_id or evt.get("type") == "stream_end":
                    yield f"data: {json.dumps(evt)}\n\n"
                sent += 1
            
            # Check if this project is done or server stopped
            if not is_running and current_project_id != project_id and sent >= len(events):
                yield f"data: {json.dumps({'type': 'stream_end'})}\n\n"
                break
            await asyncio.sleep(0.5)
    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.get("/api/health")
async def health():
    return {"status": "ok", "running": is_running, "project": current_project_id}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
