from __future__ import annotations
import os, textwrap, json, re, time
from typing import Optional, List, Callable
from dotenv import load_dotenv
from rich.console import Console
from groq import Groq

load_dotenv()
console = Console()

_groq_client: Optional[Groq] = None

def _get_groq() -> Groq:
    global _groq_client
    if _groq_client is None:
        _groq_client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))
    return _groq_client


def _call_llm(prompt: str, on_chunk: Optional[Callable] = None) -> str:
    """Call Groq (llama-3.3-70b-versatile) with streaming for fast code generation."""
    client = _get_groq()
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    for attempt in range(4):
        try:
            stream = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=16384,
                temperature=0.7,
                top_p=1.0,
                stream=True,
            )
            chunks: list[str] = []
            for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content:
                    chunks.append(delta.content)
                    if on_chunk:
                        on_chunk("".join(chunks))
            result = "".join(chunks)
            if result:
                return result
            console.print(f"  [yellow]Empty response from Groq. Retrying... ({attempt+1}/4)[/yellow]")
            time.sleep(5)
        except Exception as e:
            wait = 15 * (attempt + 1)
            console.print(f"  [yellow]Groq error: {e}. Retrying in {wait}s... ({attempt+1}/4)[/yellow]")
            time.sleep(wait)
    raise Exception("Groq: max retries exceeded")


def _clean(code: str) -> str:
    """Strip markdown fences and thinking blocks from generated output."""
    code = code.strip()
    code = re.sub(r'<think>[\s\S]*?</think>', '', code).strip()
    if code.startswith("```"):
        lines = code.splitlines()
        if lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        code = "\n".join(lines)
    return code.strip()


def _ensure_use_client(code: str, page_key: str) -> str:
    """Ensure 'use client' directive is present for interactive pages."""
    client_pages = {"services", "contact", "landing", "about"}
    if page_key in client_pages and "'use client'" not in code and '"use client"' not in code:
        console.print(f"  [yellow]Adding missing 'use client' directive to {page_key}[/yellow]")
        code = "'use client'\n\n" + code
    return code


def _save(code: str, filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w") as f:
        f.write(code)
    console.print(f"  [green]Saved: {filepath}[/green]")


SYSTEM = """You are a world-class Next.js 14 developer.
Write complete production-ready TypeScript TSX pages.
Use Tailwind CSS, Framer Motion (from 'framer-motion'), Lucide React (from 'lucide-react').
Rules: full file, no placeholders, no TODOs, real content not lorem ipsum,
fully responsive, dark theme, export default function.
CRITICAL: DO NOT import any local UI components (e.g. from src/components or @/components). ALL custom UI components (like dropdowns, accordions, etc.) MUST be built inline within the same file using standard HTML/React.
CRITICAL: Always add 'import { useState } from "react"' at the top if you use useState anywhere in the file.
CRITICAL: Only use VALID lucide-react icon names. Safe icons you can always use: ArrowRight, ArrowLeft, Check, X, Menu, Search, Star, Heart, Mail, Phone, MapPin, Globe, User, Users, Settings, HelpCircle, Info, AlertCircle, ChevronDown, ChevronRight, ExternalLink, Github, Twitter, Linkedin, MessageCircle, MessageSquare, Zap, Shield, Code, Briefcase, BookOpen, Award, BarChart, TrendingUp, Play, Image, FileText, Download, Upload, Plus, Minus, Eye, Lock, Unlock, Home, Layers, Grid, List, Share2, Bell, Calendar, Clock, Cpu, Database, Server, Cloud, Wifi.
NEVER use: Chat, Gear, LifeBuoy, or any icon name you are not 100% sure exists in lucide-react.
Return ONLY raw TSX code, no explanation, no markdown fences."""

PAGES = {
    "landing": """Generate app/page.tsx — a stunning landing page.
MUST include 'use client' at the very top of the file.
Design the layout and sections dynamically based on this requirement: {requirement}
Include a fully functional responsive navbar and footer.
Use Framer Motion to add beautiful scroll animations and hover effects.
Use Lucide React for meaningful icons.
Populate the page with highly creative, relevant, and persuasive copywriting (never use lorem ipsum).""",
    "about": """Generate app/about/page.tsx — about page.
MUST include 'use client' at the very top of the file.
Design sections dynamically based on this requirement: {requirement}
Tell a compelling story, add relevant statistics, core values, and team members if applicable.
Use consistent design language with the landing page.""",
    "services": """Generate app/services/page.tsx — services page.
MUST include 'use client' at the very top of the file.
Design the services intelligently based on the user requirement: {requirement}
Include detailed service offerings, technical details, a process/how-it-works section, and an FAQ accordion using useState.
Use high-quality React components for a premium look.""",
    "contact": """Generate app/contact/page.tsx — contact page.
MUST include 'use client' at the very top of the file.
Include a functional-looking complex contact form (using useState).
Also include supporting sections (like office info, social links, direct emails) relevant to this requirement: {requirement}""",
}


def generate_page(
    features: dict,
    page_key: str,
    feedback: Optional[List[str]] = None,
    on_chunk: Optional[Callable] = None,
) -> str:
    """Generate a Next.js TSX page using Groq based on extracted features."""
    c = features.get("color_palette", {})
    t = features.get("typography", {})
    a = features.get("aesthetic", {})
    fb = ("\nFIX THESE:\n" + "\n".join(f"- {x}" for x in feedback)) if feedback else ""
    prompt = SYSTEM + "\n\n" + textwrap.dedent(f"""
DESIGN: primary={c.get('primary','#6366f1')} secondary={c.get('secondary','#8b5cf6')}
accent={c.get('accent','#06b6d4')} bg={c.get('background','#0a0a0f')} surface={c.get('surface','#111827')}
heading={t.get('heading_font','Syne')} body={t.get('body_font','Inter')}
theme={a.get('theme','dark')} mood={a.get('mood','premium AI startup')}
requirement={features.get('user_requirement_notes','Premium AI startup')}
{fb}
PAGE: {PAGES.get(page_key, page_key)}
""").strip()
    code = _clean(_call_llm(prompt, on_chunk=on_chunk))
    code = _ensure_use_client(code, page_key)
    return code


def generate_layout(features: dict) -> str:
    """Generate root layout.tsx for Next.js 14."""
    c = features.get("color_palette", {})
    t = features.get("typography", {})
    prompt = f"""{SYSTEM}
Generate app/layout.tsx for Next.js 14.
bg={c.get('background','#0a0a0f')} text={c.get('text','#f9fafb')}
heading font={t.get('heading_font','Syne')} body font={t.get('body_font','Inter')}
Import both from next/font/google as CSS vars --font-heading --font-body.
Metadata title="NexaAI — Build Smarter AI". Import ./globals.css.
children: React.ReactNode. suppressHydrationWarning on html.
Return ONLY raw TSX."""
    return _clean(_call_llm(prompt))


def generate_tailwind_config(features: dict) -> str:
    """Generate tailwind.config.ts from extracted features."""
    c = features.get("color_palette", {})
    return f"""import type {{ Config }} from 'tailwindcss'
const config: Config = {{
  content: ['./app/**/*.{{js,ts,jsx,tsx,mdx}}','./components/**/*.{{js,ts,jsx,tsx,mdx}}'],
  darkMode: 'class',
  theme: {{
    extend: {{
      colors: {{
        primary:'{c.get("primary","#6366f1")}',secondary:'{c.get("secondary","#8b5cf6")}',
        accent:'{c.get("accent","#06b6d4")}',background:'{c.get("background","#0a0a0f")}',
        surface:'{c.get("surface","#111827")}',
      }},
      fontFamily: {{
        heading:['var(--font-heading)','sans-serif'],
        body:['var(--font-body)','sans-serif'],
      }},
      animation: {{
        'fade-up': 'fadeUp 0.6s ease forwards',
        'fade-in': 'fadeIn 0.5s ease forwards',
        'float':   'float 6s ease-in-out infinite',
      }},
      keyframes: {{
        fadeUp:  {{ '0%': {{ opacity: '0', transform: 'translateY(24px)' }}, '100%': {{ opacity: '1', transform: 'translateY(0)' }} }},
        fadeIn:  {{ '0%': {{ opacity: '0' }}, '100%': {{ opacity: '1' }} }},
        float:   {{ '0%,100%': {{ transform: 'translateY(0)' }}, '50%': {{ transform: 'translateY(-16px)' }} }},
      }},
    }},
  }},
  plugins:[],
}}
export default config
"""


def save_page(code: str, filepath: str) -> None:
    _save(code, filepath)


def save_globals_css(app_dir: str, features: dict = None) -> None:
    """Generate globals.css from extracted features."""
    if features is None:
        features = {}
    c = features.get("color_palette", {})
    t = features.get("typography", {})
    bg = c.get("background", "#0a0a0f")
    text_color = c.get("text", "#f9fafb")
    primary = c.get("primary", "#6366f1")
    heading_font = t.get("heading_font", "Syne")
    body_font = t.get("body_font", "Inter")
    primary_rgb = primary.lstrip('#')
    if len(primary_rgb) == 6:
        r, g, b = int(primary_rgb[0:2], 16), int(primary_rgb[2:4], 16), int(primary_rgb[4:6], 16)
        primary_rgba = f"{r},{g},{b}"
    else:
        primary_rgba = "99,102,241"
    css = f"""@tailwind base;
@tailwind components;
@tailwind utilities;

:root {{
  --font-heading: '{heading_font}', sans-serif;
  --font-body: '{body_font}', sans-serif;
}}

* {{ box-sizing: border-box; padding: 0; margin: 0; }}
html {{ scroll-behavior: smooth; }}
body {{
  background: {bg};
  color: {text_color};
  font-family: var(--font-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}}
::-webkit-scrollbar {{ width: 4px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{ background: rgba({primary_rgba},0.4); border-radius: 2px; }}
::-webkit-scrollbar-thumb:hover {{ background: rgba({primary_rgba},0.7); }}
::selection {{ background: rgba({primary_rgba},0.35); color: #fff; }}
h1,h2,h3,h4,h5,h6 {{ font-family: var(--font-heading); }}
"""
    _save(css, os.path.join(app_dir, "globals.css"))
