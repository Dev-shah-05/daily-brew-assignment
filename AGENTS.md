# AGENTS.md — AI Coding Guidelines for Daily Brew Assignment

This file provides context and rules for AI coding assistants working in this repository.

## Project Overview
This repository implements the GutBasket Associate Software Engineer take-home assignment for the fictional D2C coffee brand **Daily Brew**:
- **Part B (Mandatory):** Optimizing the "Brew Buddy" AI customer assistant (Python + Google Gemini `google-genai` SDK) to reduce token usage, cost, and latency without sacrificing answer quality, plus an honest benchmark against the baseline.
- **Part A (Chosen Option):** A mobile-first (375 px) product page template + date-gated offer banner built with plain HTML/CSS/JS, driven by JSON/config files.

## Planned Project Structure
```text
.
├── AGENTS.md               # Instructions & conventions for AI tools
├── AI_NOTES.md             # 3 AI mistakes caught & fixed + 1 decision against AI
├── README.md               # Setup (<5 min), benchmark results, and next steps
├── .env.example            # Template for environment variables (no real keys)
├── .gitignore              # Excludes .env, .venv/, __pycache__/, *.pyc
├── ai-logs/                # Exported AI session transcripts
├── part-b/                 # (or root, kept clean & modular)
│   ├── kb/                 # Knowledge base entries (kb-001 ... kb-020)
│   ├── eval/               # questions.txt (15 cases) & expected.md
│   ├── baseline.py         # Starter naive implementation (DO NOT MODIFY)
│   ├── brew_buddy.py       # Optimized implementation (retrieval, routing/skip, cache)
│   ├── evaluate.py         # Benchmark & scoring runner
│   ├── results_baseline.json
│   └── results_optimized.json
└── part-a/                 # Plain HTML/CSS/JS product page & offer banner
    ├── index.html
    ├── styles.css
    ├── app.js
    ├── data/               # Product JSON files (classic & hazelnut)
    └── config/             # Offer banner config (dates, promo code)
```

## Core Rules & Conventions
1. **Never hardcode API keys or secrets.** Always load `GEMINI_API_KEY` from `.env` / environment variables and keep `.env` out of Git.
2. **Never modify or delete `baseline.py` once created.** All optimizations must live in separate files so the baseline comparison remains apples-to-apples and reproducible.
3. **Always use real token counts and measurements.** Extract `input_tokens` and `output_tokens` directly from the `google-genai` API response metadata (`usage_metadata`), and measure actual wall-clock latency. Never fabricate or estimate results.
4. **Keep code simple, readable, and modular.** Prefer small, single-purpose functions with clear docstrings and minimal dependencies.
5. **Preserve existing comments and docstrings** unless directly updating the behavior they describe.
6. **Follow the 5-minute run goal:** Anyone cloning the repo should be able to install dependencies, add their `.env`, and run both Part B and Part A in under 5 minutes.
