from __future__ import annotations
import base64, json, os, re, time
from typing import Tuple
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from rich.console import Console
import requests

load_dotenv()
console = Console()

_NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
_NVIDIA_URL     = "https://integrate.api.nvidia.com/v1/chat/completions"
_VISION_MODEL   = "meta/llama-3.2-90b-vision-instruct"


def _encode_image(path: str, max_width: int = 512) -> str:
    """Resize image to max_width, encode as JPEG (< 180KB base64 for NVIDIA API)."""
    from PIL import Image
    import io
    img = Image.open(path).convert("RGB")
    if img.width > max_width:
        ratio = max_width / img.width
        img = img.resize((max_width, int(img.height * ratio)), Image.LANCZOS)
    for quality in (75, 60, 45):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        if len(b64) < 175_000:
            return b64
    img = img.resize((256, int(256 * img.height / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=40)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _screenshot_url(url: str, save_path: str = "reference_from_url.png") -> str:
    console.print(f"  [dim]Taking screenshot of {url}...[/dim]")
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
    try:
        driver.get(url)
        time.sleep(4)
        driver.save_screenshot(save_path)
        console.print(f"  [green]Screenshot saved: {save_path}[/green]")
    finally:
        driver.quit()
    return save_path


def _call_vision(image_path: str, prompt: str) -> str:
    """Call NVIDIA Llama-3.2-Vision with image embedded as HTML img tag."""
    b64 = _encode_image(image_path)
    full_prompt = f'{prompt}\n<img src="data:image/jpeg;base64,{b64}" />'

    payload = {
        "model": _VISION_MODEL,
        "messages": [{"role": "user", "content": full_prompt}],
        "max_tokens": 2048,
        "temperature": 0.3,
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {_NVIDIA_API_KEY}",
        "Accept": "application/json",
    }

    for attempt in range(4):
        try:
            resp = requests.post(_NVIDIA_URL, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            wait = 15 * (attempt + 1)
            console.print(f"  [yellow]NVIDIA vision error: {e}. Retrying in {wait}s... ({attempt+1}/4)[/yellow]")
            time.sleep(wait)
    raise Exception("NVIDIA Vision: max retries exceeded")


def _parse_json(raw: str) -> dict:
    """Robust JSON parser — handles markdown fences and thinking blocks."""
    text = raw.strip()
    text = re.sub(r'<think>[\s\S]*?</think>', '', text).strip()
    if text.startswith("```"):
        lines = text.splitlines()
        start = 1
        end = len(lines) - 1
        text = "\n".join(lines[start:end]) if end > start else "\n".join(lines[start:])
    for prefix in ("json", "JSON"):
        if text.startswith(prefix):
            text = text[len(prefix):].strip()
            break
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r'\{[\s\S]*\}', text)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    console.print("  [red]Failed to parse features JSON[/red]")
    return {}


PROMPT = """Analyze this website screenshot and extract the design system.
Return ONLY valid JSON (no markdown, no explanation):
{"color_palette":{"primary":"#hex","secondary":"#hex","accent":"#hex","background":"#hex","surface":"#hex","text":"#hex","muted":"#hex"},
"typography":{"heading_font":"name","body_font":"name","heading_weight":"700","font_scale":"comfortable"},
"layout":{"type":"single-column","max_width":"1280px","section_spacing":"large"},
"components":["navbar","hero","features","testimonials","pricing","cta","footer"],
"animations":{"style":"smooth","effects":["fade-in","slide-up","stagger"]},
"aesthetic":{"theme":"dark","mood":"premium modern AI startup","special_effects":["gradient-mesh","blur-backdrop"]},
"user_requirement_notes":"REQUIREMENT_PLACEHOLDER"}"""


def extract_features(image_path: str, user_requirement: str) -> dict:
    """Extract design features from a reference image using NVIDIA Vision."""
    console.print(f"  [dim]Analyzing reference image: {image_path}[/dim]")
    if not os.path.exists(image_path):
        console.print(f"  [red]Reference image not found: {image_path}[/red]")
        return {"user_requirement_notes": user_requirement, "_source": image_path}

    prompt = PROMPT.replace("REQUIREMENT_PLACEHOLDER", user_requirement)
    try:
        features = _parse_json(_call_vision(image_path, prompt))
        if not features:
            console.print("  [yellow]Feature extraction returned empty — using defaults[/yellow]")
    except Exception as e:
        console.print(f"  [red]Feature extraction failed: {e}[/red]")
        features = {}
    features["user_requirement_notes"] = user_requirement
    features["_source"] = image_path
    return features


def extract_features_from_url(url: str, user_requirement: str) -> dict:
    """Extract design features from a website URL (screenshot then analyse)."""
    console.print(f"  [dim]Extracting features from URL: {url}[/dim]")
    try:
        screenshot_path = _screenshot_url(url)
        return extract_features(screenshot_path, user_requirement)
    except Exception as e:
        console.print(f"  [red]URL feature extraction failed: {e}[/red]")
        return {"user_requirement_notes": user_requirement, "_source": url}
