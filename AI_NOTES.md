# AI_NOTES.md — Mistakes Caught & Decisions Made

This document tracks 3 real issues where the AI output was wrong or sub-optimal during development (and how they were caught and fixed), plus 1 architectural decision made against the AI's typical suggestion.

---

## 3 Places Where the AI Got Something Wrong or Sub-Optimal

### 1. Deprecated / Unavailable Gemini Model Names (`404` & `503`)
- **What happened:** The AI initially configured `baseline.py` to use `gemini-2.5-flash`, which failed immediately with `404 NOT_FOUND` (model deprecated for new users). Switching to `gemini-3.5-flash` then hit `503 UNAVAILABLE` under high demand.
- **How it was caught & fixed:** By running `part-b/baseline.py` directly against the live API, listing available models via `client.models.list()`, and updating both `baseline.py` and `brew_buddy.py` to use `gemini-3.5-flash-lite` (the model explicitly recommended by the API error message).

### 2. BM25 Retrieval Missed `kb-003.txt` on the Pregnancy Safety Question (Q1)
- **What happened:** On the first run of `brew_buddy.py`, Q1 (*"Is it safe to drink Daily Brew cold brew during pregnancy?"*) returned `"I am not sure about that"` instead of advising the customer to consult their doctor.
- **How it was caught & fixed:** Inspecting `part-b/results_optimized.json` revealed that common words in Q1 (`"daily"`, `"brew"`, `"cold"`, `"drink"`) matched 3 product/brewing KB entries with higher BM25 scores than `kb-003.txt`'s single match on `"pregnancy"`. Fixed by adding a medical/safety guardrail in `retrieve_top_k()` in `part-b/brew_buddy.py` so any query containing health terms (`pregnancy`, `pregnant`, `heart`, `medication`, `doctor`, `blood pressure`, `diabetes`) always includes `kb-003.txt` in the top 3 context entries.

### 3. Order-Status `skip_llm` Guardrail & Hinglish Synonym Coverage
- **What happened:** A naive keyword match for `"order"` in `is_order_status_query()` would have misrouted Q14 (*"One bottle in my order arrived leaked and damaged—can I get a replacement or refund?"*) to the generic tracking handover instead of the 48-hour damaged-order refund policy. Similarly, pure English BM25 would miss Hinglish queries like Q5 (*"Cold brew kholne ke baad kitne din chalega?"*).
- **How it was caught & fixed:** Added an explicit exclusion list (`damaged`, `leaked`, `leak`, `broken`, `refund`, `replacement`, `cancel`) in `is_order_status_query()` so damaged-order queries still go to retrieval + LLM, and added a targeted `SYNONYM_MAP` (`kholne → open`, `din → days`, `chalega → last`, `kitni → how much`, `mein → in`) in `part-b/brew_buddy.py`.

---

## 1 Decision Made Against the AI's Suggestion

### Minimal Vanilla Stack + Strict Cold-Cache Benchmarking
- **What was suggested / tempting:** Using heavier frameworks (LangChain/LlamaIndex for RAG, React/Next.js for Part A) and enabling the JSON cache during the 15-question benchmark to report artificially low latency and token counts.
- **Decision & why:** Kept the entire project dependency-light (pure Python BM25 in `part-b/brew_buddy.py` with only `google-genai` and `python-dotenv`; plain HTML/CSS/JS in `part-a/`) so anyone can run both parts in under 5 minutes without build steps. Furthermore, `part-b/evaluate.py` explicitly runs with `use_cache=False` so the 78.7% token reduction and 63.6% cost reduction reflect genuine retrieval + routing savings rather than cached repeats.
