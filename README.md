# NexaAI — AI Website Agent

Agentic system that generates a Next.js website using Gemini Vision + Selenium feedback loop.

## Quick Start

### 1. Add your Gemini API key
Edit `.env` and replace `YOUR_GEMINI_API_KEY_HERE` with your real key.
Get a free key at: https://aistudio.google.com

### 2. (Optional) Add a reference image
Drop any website screenshot as `reference.jpg` in this folder.
If not provided, the agent uses a built-in dark AI startup spec.

### 3. Install Python packages
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Install Next.js packages
```bash
cd website-output
npm install
cd ..
```

### 5. Run — open TWO terminals

**Terminal 1:**
```bash
cd website-output
npm run dev
```

**Terminal 2:**
```bash
source venv/bin/activate
python main.py
```

Press Enter when asked, then watch it generate all 4 pages automatically.

## Pages
- `/` — Landing page (hero, features, pricing, testimonials)
- `/about` — About page (team, timeline, values)
- `/services` — Services page (FAQ accordion)
- `/contact` — Contact page (form + info cards)

## How it works
1. Gemini Vision reads reference image → extracts colors, fonts, layout as JSON
2. LLM generates Next.js TSX pages using the design spec
3. Selenium takes a screenshot of each page
4. Gemini Vision compares screenshot vs reference → gives a score
5. If score < 65 → regenerates with feedback (up to 3 times)
6. Final Next.js site ready at http://localhost:3000
