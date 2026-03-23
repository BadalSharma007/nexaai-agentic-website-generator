from __future__ import annotations
import base64, json, os, re, time
from typing import Optional, Tuple, List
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


def take_screenshot(url: str, save_path: str, wait: float = 4.0) -> str:
    """Take a full-page screenshot using headless Chrome via Selenium."""
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--force-device-scale-factor=1")
    opts.add_argument("--disable-extensions")
    opts.add_argument("--disable-software-rasterizer")
    opts.add_argument("--remote-debugging-port=0")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
    try:
        driver.get(url)
        time.sleep(wait)
        try:
            total_height = driver.execute_script("return document.body.scrollHeight")
            driver.set_window_size(1440, min(total_height, 8000))
            time.sleep(1)
        except Exception:
            pass
        driver.save_screenshot(save_path)
    finally:
        driver.quit()
    console.print(f"  [dim]Screenshot saved: {save_path}[/dim]")
    return save_path


def _encode(path: str, max_width: int = 512) -> str:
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
        b64 = base64.b64encode(buf.getvalue()).decode()
        if len(b64) < 175_000:
            return b64
    # Last resort: shrink further
    img = img.resize((256, int(256 * img.height / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=40)
    return base64.b64encode(buf.getvalue()).decode()


def _call_vision(image_paths: List[str], prompt: str) -> str:
    """Call NVIDIA Llama-3.2-Vision with a single image embedded as HTML img tag."""
    # NVIDIA API requires image as <img> tag in text, supports only 1 image
    b64 = _encode(image_paths[0])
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


def _call_text_only(prompt: str) -> str:
    """Text-only review via NVIDIA (no images)."""
    payload = {
        "model": os.getenv("NVIDIA_MODEL", "moonshotai/kimi-k2.5"),
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2048,
        "temperature": 0.3,
    }
    headers = {
        "Authorization": f"Bearer {_NVIDIA_API_KEY}",
        "Content-Type": "application/json",
    }
    for attempt in range(3):
        try:
            resp = requests.post(_NVIDIA_URL, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception as e:
            wait = 10 * (attempt + 1)
            console.print(f"  [yellow]NVIDIA text fallback error: {e}. Retrying in {wait}s...[/yellow]")
            time.sleep(wait)
    raise Exception("NVIDIA text fallback: max retries exceeded")


def _parse(raw: str) -> dict:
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
    console.print(f"  [red]Failed to parse review JSON[/red]")
    console.print(f"  [dim]{text[:300]}...[/dim]")
    return {}


def review_screenshot(
    screenshot_path: str,
    reference_path: Optional[str],
    features: dict,
    threshold: Optional[int] = None,
) -> dict:
    """Evaluate generated screenshot against design spec using NVIDIA Vision."""
    if threshold is None:
        threshold = int(os.getenv("SIMILARITY_THRESHOLD", "65"))

    spec_summary = json.dumps({
        k: v for k, v in features.items() if k not in ("_source",)
    }, indent=None)[:800]

    prompt = f"""Evaluate this website screenshot against the design specification below.
Score each dimension 0-100 honestly. Return ONLY valid JSON, no markdown, no explanation:
{{"similarity_score":<0-100>,"is_similar_enough":<true if score>=65>,
"breakdown":{{"color_match":<0-100>,"layout_match":<0-100>,"typography_match":<0-100>,"component_match":<0-100>}},
"what_matches":["item1"],"improvements_needed":["fix1","fix2"],"critical_issues":[],"reviewer_notes":"brief"}}
Design spec: {spec_summary}"""

    try:
        raw = _call_vision([screenshot_path], prompt)
        review = _parse(raw)
        if not review:
            raise ValueError("Empty parse result")
    except Exception as e:
        console.print(f"  [red]Review error: {e} — marking as NOT similar[/red]")
        review = {
            "similarity_score": 0,
            "is_similar_enough": False,
            "improvements_needed": [f"Review failed: {str(e)[:120]}"],
            "what_matches": [],
            "critical_issues": [f"API error: {str(e)[:120]}"],
            "reviewer_notes": f"Error: {e}",
        }
    review["is_similar_enough"] = review.get("similarity_score", 0) >= threshold
    return review


def review_without_reference(screenshot_path: str, features: dict) -> dict:
    """Evaluate a screenshot against the design spec (no reference image)."""
    threshold = int(os.getenv("SIMILARITY_THRESHOLD", "65"))
    prompt = f"""Evaluate this website screenshot against the following design specification.
Score how well it matches the intended design.
Return ONLY JSON, no other text: {{"similarity_score":<0-100>,"is_similar_enough":<true if>=65>,
"breakdown":{{"color_match":0,"layout_match":0,"typography_match":0,"component_match":0}},
"what_matches":[],"improvements_needed":[],"critical_issues":[],"reviewer_notes":""}}
Design spec: {json.dumps(features)}"""
    try:
        review = _parse(_call_vision([screenshot_path], prompt))
        if not review:
            raise ValueError("Empty parse result")
    except Exception as e:
        console.print(f"  [red]Review error: {e} — marking as NOT similar[/red]")
        review = {
            "similarity_score": 0,
            "is_similar_enough": False,
            "improvements_needed": [f"Review failed: {str(e)[:120]}"],
            "what_matches": [],
            "critical_issues": [f"API error: {str(e)[:120]}"],
            "reviewer_notes": f"Error: {e}",
        }
    review["is_similar_enough"] = review.get("similarity_score", 0) >= threshold
    return review
