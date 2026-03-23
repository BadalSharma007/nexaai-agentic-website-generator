"""
NexaAI — Autonomous Website Generator
======================================
Entry point that builds the initial state and invokes the LangGraph workflow.
No human input required — fully autonomous loop.

Usage:
  python main.py                  # normal run
  python main.py --skip-setup     # skip layout/tailwind/css generation
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from workflow import app as langgraph_app

load_dotenv()
console = Console()

# ── Config ────────────────────────────────────────────────────────────────────
_CONFIG_FILE  = "config.json"
PROJECTS_DIR  = "projects"
NEXTJS_DIR    = "website-output"
APP_DIR       = os.path.join(NEXTJS_DIR, "app")
DEV_URL       = os.getenv("DEV_SERVER_URL", "http://localhost:3000")
MAX_ITER      = int(os.getenv("MAX_ITERATIONS", "3"))
THRESHOLD     = int(os.getenv("SIMILARITY_THRESHOLD", "65"))
# ─────────────────────────────────────────────────────────────────────────────


def _load_config() -> tuple[str, list[dict]]:
    """Load requirement + references from config.json.
    Merges design_system / layout / constraints / aesthetic into the
    requirement string so the LLM gets full context.
    """
    if not os.path.exists(_CONFIG_FILE):
        console.print(f"  [red]config.json not found — using built-in defaults[/red]")
        return (
            "A premium dark-themed AI startup website.",
            [{"type": "image", "value": "reference_from_url.png"}],
        )

    with open(_CONFIG_FILE) as f:
        cfg = json.load(f)

    requirement = cfg.get("requirement", "").strip() or "A modern professional website."

    # ── Enrich requirement with design_system, layout, constraints, aesthetic ─
    extras: list[str] = []

    design = cfg.get("design_system", {})
    if design:
        palette = design.get("color_palette", {})
        if palette:
            colors = ", ".join(f"{k}: {v}" for k, v in palette.items())
            extras.append(f"Color palette — {colors}.")
        typo = design.get("typography", {})
        if typo:
            extras.append(
                f"Typography — font: {typo.get('font_family', '')}, "
                f"heading size: {typo.get('heading', {}).get('size', '')}, "
                f"weight: {typo.get('heading', {}).get('weight', '')}."
            )

    layout = cfg.get("layout", {})
    if layout:
        nav = layout.get("navbar", {})
        if nav:
            nav_links = ", ".join(nav.get("center", []))
            extras.append(
                f"Navbar: {nav.get('style', '')} positioned {nav.get('position', '')}. "
                f"Links: {nav_links}. Right CTA: '{nav.get('right', {}).get('label', '')}'."
            )
        hero = layout.get("hero_section", {})
        if hero:
            extras.append(
                f"Hero: {hero.get('layout', '')} layout, "
                f"components: {', '.join(hero.get('components', []))}."
            )
        blog = layout.get("blog_section", {})
        if blog:
            extras.append(
                f"Blog section: {blog.get('structure', '')}. "
                f"Card bg: {blog.get('card_style', {}).get('background', '')}."
            )

    constraints = cfg.get("constraints", [])
    if constraints:
        extras.append("Constraints: " + " | ".join(constraints) + ".")

    aesthetic = cfg.get("aesthetic", "")
    if aesthetic:
        extras.append(f"Aesthetic: {aesthetic}")

    if extras:
        requirement = requirement + "\n\n" + "\n".join(extras)

    # ── References ────────────────────────────────────────────────────────────
    sources: list[dict] = []
    img = cfg.get("reference_image", "").strip()
    url = cfg.get("reference_url", "").strip()
    if img:
        sources.append({"type": "image", "value": img})
    if url:
        sources.append({"type": "url", "value": url})

    console.print("  [green]Loaded config.json[/green]")
    console.print(f"  [dim]Requirement: {requirement[:100]}{'...' if len(requirement) > 100 else ''}[/dim]")
    for s in sources:
        console.print(f"  [dim]Reference ({s['type']}): {s['value']}[/dim]")
    if not sources:
        console.print("  [dim]No reference provided — using default dark AI spec[/dim]")

    return requirement, sources


def _next_project_number() -> int:
    """Return the next project number by scanning projects/project_NNN_* folders."""
    os.makedirs(PROJECTS_DIR, exist_ok=True)
    existing = glob.glob(os.path.join(PROJECTS_DIR, "project_*"))
    numbers = []
    for path in existing:
        m = re.match(r"project_(\d+)_", os.path.basename(path))
        if m:
            numbers.append(int(m.group(1)))
    return max(numbers, default=0) + 1


def _slug(text: str, max_words: int = 5) -> str:
    """Turn first N words of text into a safe folder-name slug."""
    words = re.sub(r"[^a-zA-Z0-9 ]", "", text).lower().split()
    return "_".join(words[:max_words]) or "project"


def _archive_project(requirement: str, report: dict) -> str:
    """Copy generated files + screenshots + report into projects/project_NNN_name/."""
    num    = _next_project_number()
    name   = _slug(requirement)
    folder = os.path.join(PROJECTS_DIR, f"project_{num:03d}_{name}")
    os.makedirs(folder, exist_ok=True)

    # Next.js app source files
    app_src = APP_DIR
    app_dst = os.path.join(folder, "app")
    if os.path.exists(app_src):
        shutil.copytree(app_src, app_dst, dirs_exist_ok=True)

    # tailwind + other root config files
    for fname in ("tailwind.config.ts", "globals.css", "next.config.js"):
        src = os.path.join(NEXTJS_DIR, fname)
        if os.path.exists(src):
            shutil.copy2(src, folder)

    # Screenshots
    for shot in glob.glob("screenshot_*.png"):
        shutil.copy2(shot, folder)

    # Config snapshot + report
    if os.path.exists(_CONFIG_FILE):
        shutil.copy2(_CONFIG_FILE, folder)
    report_path = os.path.join(folder, "report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)

    return folder


# ─────────────────────────────────────────────────────────────────────────────

def _server_alive(url: str) -> bool:
    import socket
    from urllib.parse import urlparse
    parsed = urlparse(url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 3000
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def _start_dev_server() -> subprocess.Popen | None:
    if _server_alive(DEV_URL):
        console.print(f"  [green]Dev server already running at {DEV_URL}[/green]")
        return None
    console.print(f"  [cyan]Starting Next.js dev server (cd {NEXTJS_DIR} && npm run dev)...[/cyan]")
    proc = subprocess.Popen(
        ["npm", "run", "dev"], cwd=NEXTJS_DIR,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    console.print(f"  [dim]Dev server PID: {proc.pid} — waiting up to 60s...[/dim]")
    deadline = time.time() + 60
    while time.time() < deadline:
        if _server_alive(DEV_URL):
            console.print(f"  [green]Dev server is up at {DEV_URL}[/green]")
            return proc
        time.sleep(2)
    console.print(f"  [yellow]Dev server didn't respond in 60s — continuing anyway[/yellow]")
    return proc


def run():
    console.print(Panel.fit(
        "[bold cyan]NexaAI — Agentic Website Generator[/bold cyan]\n"
        "[dim]LangGraph · Gemini Vision · Groq · Selenium · Next.js 14[/dim]\n"
        "[dim]Fully autonomous iterative design-and-feedback loop[/dim]",
        border_style="cyan",
    ))

    skip_setup = "--skip-setup" in sys.argv

    console.print("\n[bold]Step 1[/bold] Loading config...")
    user_requirement, reference_sources = _load_config()

    console.print("\n[bold]Step 2[/bold] Starting Next.js dev server...")
    dev_proc = _start_dev_server()

    console.print("\n[bold]Step 3[/bold] Invoking LangGraph workflow...\n")

    initial_state = {
        "user_requirement":  user_requirement,
        "reference_sources": reference_sources,
        "nextjs_dir":        NEXTJS_DIR,
        "app_dir":           APP_DIR,
        "dev_url":           DEV_URL,
        "max_iterations":    MAX_ITER,
        "threshold":         THRESHOLD,
        "skip_setup":        skip_setup,
        "valid_references":  [],
        "design_features":   {},
        "pages_queue":       [],
        "current_page":      {},
        "current_iteration": 0,
        "current_feedback":  [],
        "current_screenshot": "",
        "current_review":    {},
        "generated_pages":   {},
        "page_reports":      {},
        "run_log":           [],
        "all_done":          False,
        "_route_hint":       "",
    }

    run_start = datetime.now()

    try:
        final_state = langgraph_app.invoke(initial_state)
    except Exception as e:
        console.print(f"\n[red bold]Workflow error: {e}[/red bold]")
        raise
    finally:
        if dev_proc:
            console.print(f"\n  [dim]Shutting down dev server (PID {dev_proc.pid})...[/dim]")
            dev_proc.terminate()

    # ── Summary table ─────────────────────────────────────────────────────────
    console.rule("[bold green]ALL DONE[/bold green]")
    summary = Table(title="Final Results", border_style="green")
    summary.add_column("Page",       style="cyan")
    summary.add_column("Score")
    summary.add_column("Iterations")
    summary.add_column("Status")

    page_reports = final_state.get("page_reports", {})
    for page_key in ["landing", "about", "services", "contact"]:
        pr     = page_reports.get(page_key, {})
        score  = pr.get("final_score", "-")
        iters  = len(pr.get("iterations", []))
        status = "[green]✓ Approved[/green]" if pr.get("approved") else "[yellow]Best effort[/yellow]"
        summary.add_row(page_key, str(score), str(iters), status)
    console.print(summary)

    # ── Build report dict ─────────────────────────────────────────────────────
    report = {
        "run_started":        run_start.isoformat(),
        "run_completed":      datetime.now().isoformat(),
        "user_requirement":   user_requirement,
        "max_iterations":     MAX_ITER,
        "similarity_threshold": THRESHOLD,
        "features_source": (
            final_state.get("valid_references", [{}])[0].get("value", "default_spec")
            if final_state.get("valid_references") else "default_spec"
        ),
        "pages":   page_reports,
        "run_log": final_state.get("run_log", []),
    }

    # Also save flat report.json in nexaai/ root (quick access)
    with open("report.json", "w") as f:
        json.dump(report, f, indent=2, default=str)

    # ── Archive project ───────────────────────────────────────────────────────
    console.print("\n[bold]Step 4[/bold] Archiving project...")
    project_folder = _archive_project(user_requirement, report)
    console.print(f"  [green]Saved to: {project_folder}[/green]")

    console.print(f"\n  Report:  [dim]report.json[/dim]")
    console.print(f"  Open:    [cyan]{DEV_URL}[/cyan]")
    console.print(f"  Project: [cyan]{project_folder}[/cyan]\n")


if __name__ == "__main__":
    run()
