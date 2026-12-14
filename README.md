# Daily Brew — Associate Software Engineer Take-Home Assignment

Implementation of **Part B (Mandatory: Brew Buddy AI Assistant Optimization)** and **Part A (Product Page Template + Date-Gated Offer Banner)** for the fictional D2C coffee brand **Daily Brew**.

---

## Run in Under 5 Minutes

### Prerequisites
- Python 3.10+
- A Google Gemini API key (`GEMINI_API_KEY`)

### 1. Part B — Brew Buddy Benchmark (Python + `google-genai`)
```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure your API key
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY=your_actual_key

# 4. Run the baseline (naive full-KB prompt)
python part-b/baseline.py

# 5. Run the optimized version & print comparison
python part-b/evaluate.py
```

### 2. Part A — Product Page Template & Offer Banner (Plain HTML/CSS/JS)
```powershell
python -m http.server 8000 --directory part-a
```
Open in your browser:
- Classic Cold Brew: `http://localhost:8000/` (test at **375 px** width in DevTools)
- Hazelnut Cold Brew (same template, different JSON): `http://localhost:8000/?product=hazelnut`
- Test expired/future offer banner date: `http://localhost:8000/?offerDate=2027-01-01`

---

## Part B: Brew Buddy Optimization & Benchmark

### Why These Optimizations
Instead of pasting all 17 knowledge base entries into every prompt, [brew_buddy.py](file:///c:/Users/Admin/OneDrive/Desktop/GutBasket%20Assignment/part-b/brew_buddy.py) combines three simple, zero-dependency techniques:
1. **Order-Status Skip (`skip_llm`):** Detects tracking / "where is my order" queries (while explicitly excluding damaged/leaked refund requests) and returns the fixed support handover message with **0 LLM tokens** and **0.00 s** latency.
2. **BM25 Retrieval + Hinglish Synonym Map:** Scores all 17 `/kb` files in pure Python and sends only the **top 3** entries, with a Hinglish synonym map (`kholne → open`, `din → days`, `chalega → last`, `kitni → how much`, `mein → in`) and a medical/safety guardrail so `kb-003.txt` is always included for pregnancy/heart/medication questions.
3. **Normalized-Question JSON Cache (`cache.json`):** Stores repeated/near-identical questions locally (`use_cache=True` in production; `use_cache=False` during the 15-question benchmark for an honest cold-cache comparison).

### Measured Results (15 Questions, Cold Cache)

**Cost formula** (`gemini-3.5-flash-lite` at `$0.30 / 1M` input tokens, `$2.50 / 1M` output tokens, `1 USD = ₹85`):
$$\text{Cost per 1,000 Qs (₹)} = \left(\frac{\text{avg\_in}}{1{,}000} \times \$0.30 + \frac{\text{avg\_out}}{1{,}000} \times \$2.50\right) \times 85$$

| Version | Avg Input Tokens | Avg Output Tokens | Est. Cost / 1,000 Qs (₹) | Avg Latency (s) | Good Answers |
| --- | ---: | ---: | ---: | ---: | :---: |
| **Baseline** (`baseline.py`) | 1,148.8 | 34.9 | ₹36.70 | 3.15 s | 15 / 15 |
| **Optimized** (`brew_buddy.py`) | **244.2** | **33.6** | **₹13.37** | 14.54 s* | **15 / 15** |

- **Input token reduction:** **78.7%** (`1,148.8 → 244.2`)
- **Estimated cost reduction:** **63.6%** (`₹36.70 → ₹13.37` per 1,000 questions)
- **\*Honest latency note:** Question 9 in the optimized run hit a transient SDK retry/network stall of `204.49 s`, raising the raw mean to `14.54 s`. Across the other 14 questions, average latency was **`0.97 s`** (`0.00 s` for `skip_llm`, `0.69 s–2.50 s` for `llm`), compared to `1.04 s` for Baseline Q2–Q15 (Baseline Q1 also had a `32.60 s` cold start).

---

## Bonus: Part B — Dubai Expansion Without Copy-Pasting
To support a second country (Dubai, AED prices, faster chilled-van SLAs, English/Arabic customers) without duplicating `brew_buddy.py`:
- Drive country-specific metadata (currency, delivery SLA, supported languages, support email, and KB folder path) from [markets.json](file:///c:/Users/Admin/OneDrive/Desktop/GutBasket%20Assignment/part-b/config/markets.json).
- Scope knowledge base files by market/locale (`/kb/in/`, `/kb/ae/en/`, `/kb/ae/ar/`) and pass `market="ae"` and `lang="ar"` into `answer(question, market=..., lang=...)`.
- Parameterize `ORDER_HANDOVER_REPLY` and `SYSTEM_PROMPT` from the market config so the same retrieval, routing, and caching pipeline serves both India and Dubai cleanly.

---

## Bonus: Part A — Safe Live Release Plan
To ship [part-a/](file:///c:/Users/Admin/OneDrive/Desktop/GutBasket%20Assignment/part-a/) safely on a live D2C store:
1. **Staging Preview:** Deploy to a preview URL (e.g., Netlify/Vercel preview or Shopify theme preview) before merging to production.
2. **Pre-Release Checks:** Verify both `?product=classic` and `?product=hazelnut` at **375 px** mobile width (zero horizontal overflow) and test offer banner boundaries using `?offerDate=2026-11-30` (before), `?offerDate=2026-12-14` (active), and `?offerDate=2027-01-01` (expired).
3. **Instant Rollback:** Because the banner is driven by [offer-config.json](file:///c:/Users/Admin/OneDrive/Desktop/GutBasket%20Assignment/part-a/config/offer-config.json) and product content by `data/*.json`, a broken promo or typo can be rolled back in seconds by reverting the JSON file (or setting `endDate` to yesterday) without touching HTML/JS.

---

## What I'd Do Next With Another Week
1. **Automated LLM-as-Judge + CI Eval:** Add a regression script that scores all 15+ test cases automatically on every KB or prompt edit.
2. **Semantic + Lexical Hybrid Retrieval:** Combine BM25 with lightweight embeddings (`gemini-embedding-001`) for synonyms and multi-language queries (e.g., Arabic/Hinglish) without maintaining a manual synonym list.
3. **Order Lookup Integration:** Connect the `skip_llm` order-status handler to the real order/shipping API (by phone or order ID) so customers get live tracking instead of just a support handover.
4. **Live Store Telemetry:** Log cache hit rate, retrieval scores, and "not sure" fallback rate to spot missing KB entries early.
