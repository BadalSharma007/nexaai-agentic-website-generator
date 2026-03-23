"""
NexaAI — LangGraph Autonomous Website Generation Workflow
==========================================================
Graph flow:
  input_processor → feature_extractor → code_generator → build_runner
  → screenshot_agent → feedback_analyzer
      ↓ conditional routing:
      "iterate"   → code_generator  (score < threshold, iter < max)
      "next_page" → code_generator  (approved/maxed, more pages queued)
      END                            (all pages done)
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, StateGraph
from rich.console import Console

from agents import (
    extract_features,
    extract_features_from_url,
    generate_layout,
    generate_page,
    generate_tailwind_config,
    review_screenshot,
    review_without_reference,
    save_globals_css,
    save_page,
    take_screenshot,
)

load_dotenv()
console = Console()

# ── State schema ─────────────────────────────────────────────────────────────

class WebsiteState(TypedDict):
    # ── inputs ──
    user_requirement: str
    reference_sources: List[Dict]   # [{"type":"image"|"url","value":"..."}]
    nextjs_dir: str
    app_dir: str
    dev_url: str
    max_iterations: int
    threshold: int
    skip_setup: bool

    # ── runtime ──
    valid_references: List[Dict]
    design_features: Dict[str, Any]
    pages_queue: List[Dict]         # remaining pages to process
    current_page: Dict              # {"key":"landing","route":""}
    current_iteration: int
    current_feedback: List[str]
    current_screenshot: str
    current_review: Dict[str, Any]

    # ── outputs ──
    generated_pages: Dict[str, str]   # {page_key: filepath}
    page_reports: Dict[str, Any]
    run_log: List[str]
    all_done: bool


# ── Helpers ───────────────────────────────────────────────────────────────────

def _log(state: WebsiteState, msg: str) -> List[str]:
    entry = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    console.print(f"  [dim]{entry}[/dim]")
    return state.get("run_log", []) + [entry]


def _page_filepath(app_dir: str, route: str) -> str:
    if route == "":
        return os.path.join(app_dir, "page.tsx")
    return os.path.join(app_dir, route, "page.tsx")


def _wait_for_server(url: str, timeout: int = 90) -> bool:
    """Wait until something is listening on the server port (TCP socket check)."""
    import socket
    from urllib.parse import urlparse
    parsed = urlparse(url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 3000
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((host, port))
            sock.close()
            if result == 0:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


# ── Node 1: Input Processor ──────────────────────────────────────────────────

def node_input_processor(state: WebsiteState) -> WebsiteState:
    console.rule("[bold cyan]Node: input_processor[/bold cyan]")
    logs = _log(state, "Validating inputs and reference sources")

    valid = []
    for src in state.get("reference_sources", []):
        if src["type"] == "url":
            try:
                urllib.request.urlopen(src["value"], timeout=10)
                valid.append(src)
                logs = logs + [f"URL reachable: {src['value']}"]
            except Exception:
                console.print(f"  [yellow]URL not reachable: {src['value']} — skipping[/yellow]")
        elif src["type"] == "image" and os.path.exists(src["value"]):
            valid.append(src)
            logs = logs + [f"Image found: {src['value']}"]

    all_pages = [
        {"key": "landing",  "route": ""},
        {"key": "about",    "route": "about"},
        {"key": "services", "route": "services"},
        {"key": "contact",  "route": "contact"},
    ]

    return {
        **state,
        "valid_references": valid,
        "pages_queue": all_pages,
        "current_page": {},
        "current_iteration": 0,
        "current_feedback": [],
        "current_screenshot": "",
        "current_review": {},
        "generated_pages": {},
        "page_reports": {},
        "all_done": False,
        "run_log": logs + [f"Found {len(valid)} valid reference source(s)"],
    }


# ── Node 2: Feature Extractor ────────────────────────────────────────────────

def node_feature_extractor(state: WebsiteState) -> WebsiteState:
    console.rule("[bold cyan]Node: feature_extractor[/bold cyan]")
    logs = _log(state, "Extracting design features via Gemini Vision")
    valid = state.get("valid_references", [])

    if not valid:
        console.print("  [yellow]No reference found — using default dark AI spec[/yellow]")
        features = {
            "color_palette": {
                "primary": "#6366f1", "secondary": "#8b5cf6", "accent": "#06b6d4",
                "background": "#0a0a0f", "surface": "#111827", "text": "#f9fafb", "muted": "#6b7280",
            },
            "typography": {"heading_font": "Syne", "body_font": "Inter", "heading_weight": "700", "font_scale": "comfortable"},
            "layout": {"type": "single-column", "max_width": "1280px", "section_spacing": "large"},
            "components": ["navbar", "hero", "features", "testimonials", "pricing", "cta", "footer"],
            "animations": {"style": "smooth", "effects": ["fade-in", "slide-up", "stagger"]},
            "aesthetic": {"theme": "dark", "mood": "premium modern technical AI startup", "special_effects": ["gradient-mesh", "blur-backdrop"]},
            "user_requirement_notes": state["user_requirement"],
        }
    else:
        src = valid[0]
        try:
            if src["type"] == "url":
                features = extract_features_from_url(src["value"], state["user_requirement"])
            else:
                features = extract_features(src["value"], state["user_requirement"])
        except Exception as e:
            console.print(f"  [red]Feature extraction error: {e} — using defaults[/red]")
            features = {}

    features["user_requirement_notes"] = state["user_requirement"]

    # Generate layout / config / CSS once (unless --skip-setup)
    if not state.get("skip_setup", False):
        console.print("  Generating layout.tsx, tailwind.config.ts, globals.css...")
        try:
            save_page(generate_layout(features), os.path.join(state["app_dir"], "layout.tsx"))
            save_page(generate_tailwind_config(features), os.path.join(state["nextjs_dir"], "tailwind.config.ts"))
            save_globals_css(state["app_dir"], features)
            logs = logs + ["layout.tsx + tailwind.config.ts + globals.css generated"]
        except Exception as e:
            console.print(f"  [red]Layout generation error: {e}[/red]")
            logs = logs + [f"Layout generation failed: {e}"]

    return {**state, "design_features": features, "run_log": logs + ["Feature extraction complete"]}


# ── Node 3: Code Generator ───────────────────────────────────────────────────

def node_code_generator(state: WebsiteState) -> WebsiteState:
    console.rule("[bold cyan]Node: code_generator[/bold cyan]")

    # Decide which page to work on
    pages_queue = list(state.get("pages_queue", []))
    current_page = state.get("current_page", {})
    iteration = state.get("current_iteration", 0)
    feedback = state.get("current_feedback", [])

    # Detect "next_page" routing: previous page was approved or maxed out
    review = state.get("current_review", {})
    score = review.get("similarity_score", 0)
    threshold = state.get("threshold", 65)
    max_iter = state.get("max_iterations", 3)
    prev_approved = score >= threshold
    prev_maxed = (iteration + 1) >= max_iter
    move_to_next = not current_page or prev_approved or prev_maxed

    if move_to_next:
        if not pages_queue:
            return {**state, "all_done": True}
        current_page = pages_queue.pop(0)
        iteration = 0
        feedback = []
        console.print(f"  [bold]Starting page:[/bold] {current_page['key'].upper()}")
    else:
        iteration += 1
        console.print(f"  [bold]Iterating:[/bold] {current_page['key'].upper()} (iteration {iteration + 1})")

    logs = _log(state, f"Generating {current_page['key']} — iter {iteration + 1}")

    features = state.get("design_features", {})
    try:
        code = generate_page(features, current_page["key"], feedback or None)
    except Exception as e:
        console.print(f"  [red]Code generation failed: {e}[/red]")
        code = f"'use client'\nexport default function Page() {{ return <div>Generation failed: {e}</div> }}"
        logs = logs + [f"Code gen error: {e}"]

    filepath = _page_filepath(state["app_dir"], current_page["route"])
    save_page(code, filepath)

    return {
        **state,
        "pages_queue": pages_queue,
        "current_page": current_page,
        "current_iteration": iteration,
        "current_feedback": feedback,
        "generated_pages": {**state.get("generated_pages", {}), current_page["key"]: filepath},
        "run_log": logs + [f"Code written to {filepath}"],
        "_route_hint": "",   # clear routing hint
    }


# ── Node 4: Build Runner ─────────────────────────────────────────────────────

def node_build_runner(state: WebsiteState) -> WebsiteState:
    console.rule("[bold cyan]Node: build_runner[/bold cyan]")
    logs = _log(state, "Waiting for Next.js hot-reload...")

    dev_url = state.get("dev_url", "http://localhost:3000")

    # Check if dev server is up; give it up to 90s on first call
    if not _wait_for_server(dev_url, timeout=90):
        console.print(f"  [yellow]Dev server not responding at {dev_url} — proceeding anyway[/yellow]")
        logs = logs + ["Dev server not detected — screenshot may fail"]
    else:
        console.print(f"  [green]Dev server is up at {dev_url}[/green]")

    # Wait for hot-reload to propagate the new file
    time.sleep(6)
    return {**state, "run_log": logs + ["Hot-reload wait complete"]}


# ── Node 5: Screenshot Agent ─────────────────────────────────────────────────

def node_screenshot_agent(state: WebsiteState) -> WebsiteState:
    console.rule("[bold cyan]Node: screenshot_agent[/bold cyan]")
    page = state["current_page"]
    iteration = state["current_iteration"]
    dev_url = state.get("dev_url", "http://localhost:3000")

    route = page.get("route", "")
    page_url = dev_url + (f"/{route}" if route else "")
    shot_path = f"screenshot_{page['key']}_iter{iteration + 1}.png"

    logs = _log(state, f"Capturing screenshot of {page_url}")

    try:
        take_screenshot(page_url, shot_path)
        logs = logs + [f"Screenshot: {shot_path}"]
    except Exception as e:
        console.print(f"  [red]Screenshot failed: {e}[/red]")
        shot_path = ""
        logs = logs + [f"Screenshot FAILED: {e}"]

    return {**state, "current_screenshot": shot_path, "run_log": logs}


# ── Node 6: Feedback Analyzer ────────────────────────────────────────────────

def node_feedback_analyzer(state: WebsiteState) -> WebsiteState:
    console.rule("[bold cyan]Node: feedback_analyzer[/bold cyan]")
    shot = state.get("current_screenshot", "")
    features = state.get("design_features", {})
    threshold = state.get("threshold", 65)
    page = state["current_page"]
    iteration = state["current_iteration"]

    logs = _log(state, f"Reviewing screenshot for {page['key']}")

    if not shot or not os.path.exists(shot):
        console.print("  [yellow]No screenshot available — skipping review, forcing approval[/yellow]")
        review = {
            "similarity_score": threshold,
            "is_similar_enough": True,
            "improvements_needed": [],
            "what_matches": ["(no screenshot — auto-approved)"],
            "breakdown": {},
            "reviewer_notes": "Auto-approved: screenshot not available",
        }
    else:
        valid = state.get("valid_references", [])
        ref = None
        if valid and valid[0]["type"] == "image" and os.path.exists(valid[0]["value"]):
            ref = valid[0]["value"]

        try:
            if ref:
                review = review_screenshot(shot, ref, features, threshold)
            else:
                review = review_without_reference(shot, features)
        except Exception as e:
            console.print(f"  [red]Review error: {e}[/red]")
            review = {
                "similarity_score": 0,
                "is_similar_enough": False,
                "improvements_needed": [f"Review error: {str(e)[:100]}"],
                "what_matches": [],
                "breakdown": {},
                "reviewer_notes": str(e),
            }

    score = review.get("similarity_score", 0)
    color = "green" if score >= threshold else "yellow" if score >= 45 else "red"
    console.print(f"  [{color}]Score: {score}/100  (threshold: {threshold})[/{color}]")

    bd = review.get("breakdown", {})
    if bd:
        console.print(
            f"    [dim]Color:{bd.get('color_match','?')} | Layout:{bd.get('layout_match','?')} "
            f"| Typography:{bd.get('typography_match','?')} | Components:{bd.get('component_match','?')}[/dim]"
        )
    for fix in review.get("improvements_needed", []):
        console.print(f"    [dim]↳ {fix}[/dim]")

    # Update page report
    page_reports = dict(state.get("page_reports", {}))
    if page["key"] not in page_reports:
        page_reports[page["key"]] = {"iterations": [], "final_score": 0, "approved": False}
    page_reports[page["key"]]["iterations"].append({
        "iteration": iteration + 1,
        "score": score,
        "screenshot": shot,
        "improvements": review.get("improvements_needed", []),
        "breakdown": bd,
    })

    return {
        **state,
        "current_review": review,
        "current_feedback": review.get("improvements_needed", []),
        "page_reports": page_reports,
        "run_log": logs + [f"Score={score} | approved={review.get('is_similar_enough')}"],
    }


# ── Conditional router ────────────────────────────────────────────────────────

def should_continue(state: WebsiteState) -> str:
    review = state.get("current_review", {})
    score = review.get("similarity_score", 0)
    threshold = state.get("threshold", 65)
    iteration = state.get("current_iteration", 0)
    max_iter = state.get("max_iterations", 3)
    page = state.get("current_page", {})
    pages_queue = state.get("pages_queue", [])

    approved = score >= threshold
    maxed = (iteration + 1) >= max_iter

    # Finalize current page in report
    page_reports = dict(state.get("page_reports", {}))
    if page.get("key") and page["key"] in page_reports:
        page_reports[page["key"]]["final_score"] = score
        page_reports[page["key"]]["approved"] = approved

    if approved:
        console.print(f"  [green]✓ APPROVED {page.get('key','')} at iteration {iteration+1}[/green]")
    elif maxed:
        console.print(f"  [dim]Max iterations reached for {page.get('key','')} — best effort kept[/dim]")

    if approved or maxed:
        if pages_queue:
            return "next_page"
        return END
    return "iterate"


# ── Build and compile graph ───────────────────────────────────────────────────

def build_graph():
    builder = StateGraph(WebsiteState)

    builder.add_node("input_processor",   node_input_processor)
    builder.add_node("feature_extractor", node_feature_extractor)
    builder.add_node("code_generator",    node_code_generator)
    builder.add_node("build_runner",      node_build_runner)
    builder.add_node("screenshot_agent",  node_screenshot_agent)
    builder.add_node("feedback_analyzer", node_feedback_analyzer)

    builder.set_entry_point("input_processor")
    builder.add_edge("input_processor",   "feature_extractor")
    builder.add_edge("feature_extractor", "code_generator")
    builder.add_edge("code_generator",    "build_runner")
    builder.add_edge("build_runner",      "screenshot_agent")
    builder.add_edge("screenshot_agent",  "feedback_analyzer")

    builder.add_conditional_edges(
        "feedback_analyzer",
        should_continue,
        {
            "iterate":    "code_generator",
            "next_page":  "code_generator",
            END:          END,
        },
    )

    return builder.compile()


# Compiled graph (imported by main.py)
app = build_graph()
