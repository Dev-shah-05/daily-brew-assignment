"""Optimized Brew Buddy assistant using order-status skip, BM25 retrieval, and JSON caching."""

import glob
import json
import math
import os
import re
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
CACHE_PATH = BASE_DIR / "cache.json"

load_dotenv(ROOT_DIR / ".env")
_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""

ORDER_HANDOVER_REPLY = (
    "I'm sorry to hear your order hasn't arrived yet! Orders typically ship in "
    "1–2 business days and delivery takes 3–7 business days depending on your pin code. "
    "Please share your order number and I'll hand this over to our support team right away."
)

# Maps Hinglish words and common query variants to KB terms for better retrieval.
SYNONYM_MAP = {
    "kholne": ["open", "opened", "opening"],
    "baad": ["after", "once"],
    "din": ["days", "day"],
    "chalega": ["last", "finish", "within"],
    "kitni": ["how", "much", "about"],
    "kitne": ["how", "many", "days"],
    "mein": ["in"],
    "aur": ["and"],
    "bhai": [],
    "hoti": ["is", "contain"],
    "hai": ["is"],
    "calories": ["kcal", "calories"],
    "price": ["priced", "price", "mrp"],
    "discount": ["discount", "promo", "code", "offer"],
    "hot": ["boil", "microwave", "hot"],
    "opening": ["open", "opened", "opening"],
    "opened": ["open", "opened", "opening"],
}


def load_kb_entries():
    """Load each KB file as a (filename, text) tuple."""
    entries = []
    for path in sorted(glob.glob(str(BASE_DIR / "kb" / "*"))):
        with open(path, encoding="utf-8") as f:
            entries.append((Path(path).name, f.read().strip()))
    return entries


def tokenize(text):
    """Tokenize text to lowercase words and expand with Hinglish/domain synonyms."""
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    expanded = []
    for tok in raw_tokens:
        expanded.append(tok)
        if tok in SYNONYM_MAP:
            expanded.extend(SYNONYM_MAP[tok])
    return expanded


def retrieve_top_k(question, kb_entries, k=3):
    """Rank KB entries with BM25 and return the top-k entries joined as text."""
    docs = [tokenize(text) for _, text in kb_entries]
    num_docs = len(docs)
    avg_dl = sum(len(d) for d in docs) / max(num_docs, 1)

    # Document frequency for each term across KB entries.
    df = Counter()
    for d in docs:
        for term in set(d):
            df[term] += 1

    query_tokens = tokenize(question)
    k1 = 1.5
    b = 0.75
    scored = []

    for idx, doc_tokens in enumerate(docs):
        tf = Counter(doc_tokens)
        dl = len(doc_tokens)
        score = 0.0
        for q_tok in query_tokens:
            if tf[q_tok] == 0:
                continue
            idf = math.log((num_docs - df[q_tok] + 0.5) / (df[q_tok] + 0.5) + 1.0)
            freq = tf[q_tok]
            denom = freq + k1 * (1.0 - b + b * (dl / max(avg_dl, 1.0)))
            score += idf * (freq * (k1 + 1.0)) / denom
        scored.append((score, idx))

    scored.sort(key=lambda item: item[0], reverse=True)
    top_indices = [idx for _, idx in scored[:k]]

    # Safety guardrail: always include kb-003 (health-safety) for medical/safety queries.
    health_terms = ("pregnancy", "pregnant", "heart", "medication", "medicine", "doctor", "blood pressure", "diabetes")
    q_lower = question.lower()
    if any(term in q_lower for term in health_terms):
        kb003_idx = next((i for i, (name, _) in enumerate(kb_entries) if name == "kb-003.txt"), None)
        if kb003_idx is not None and kb003_idx not in top_indices:
            top_indices = [kb003_idx] + top_indices[: k - 1]

    top_entries = [kb_entries[idx][1] for idx in top_indices]
    return "\n\n".join(top_entries)


def is_order_status_query(question):
    """Return True for order-tracking/status queries, excluding damaged/refund issues."""
    q = question.lower()
    excluded_terms = ("damaged", "leaked", "leak", "broken", "refund", "replace", "replacement", "cancel")
    if any(term in q for term in excluded_terms):
        return False

    order_patterns = (
        "where is my order",
        "order status",
        "track my order",
        "hasn't arrived",
        "has not arrived",
        "not arrived",
        "order arrived",
        "when will my order",
    )
    return any(pat in q for pat in order_patterns)


def normalize_question(question):
    """Normalize question text for cache lookups."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", question.lower())).strip()


def load_cache():
    """Load the JSON response cache if it exists."""
    if CACHE_PATH.exists():
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache):
    """Persist the JSON response cache to disk."""
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


def call_llm(system, user):
    """Call Gemini 3.5 Flash Lite and return (answer_text, input_tokens, output_tokens)."""
    response = _client.models.generate_content(
        model=MODEL_NAME,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
        ),
    )
    usage = response.usage_metadata
    input_tokens = (usage.prompt_token_count or 0) if usage else 0
    output_tokens = (usage.candidates_token_count or 0) if usage else 0
    return (response.text or "").strip(), input_tokens, output_tokens


def answer(question, use_cache=True, kb_entries=None):
    """Answer a customer question using skip-LLM routing, caching, and top-3 retrieval."""
    start = time.time()

    # 1. Skip LLM for straightforward order-status / tracking questions.
    if is_order_status_query(question):
        return {
            "question": question,
            "answer": ORDER_HANDOVER_REPLY,
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.time() - start, 4),
            "route": "skip_llm",
        }

    # 2. Check normalized-question cache if enabled.
    norm_q = normalize_question(question)
    cache = load_cache() if use_cache else {}
    if use_cache and norm_q in cache:
        return {
            "question": question,
            "answer": cache[norm_q],
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.time() - start, 4),
            "route": "cache",
        }

    # 3. Retrieve top-3 relevant KB entries and call LLM.
    entries = kb_entries if kb_entries is not None else load_kb_entries()
    top_kb = retrieve_top_k(question, entries, k=3)
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=top_kb), question)

    if use_cache:
        cache[norm_q] = text
        save_cache(cache)

    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
        "route": "llm",
    }


if __name__ == "__main__":
    questions_path = BASE_DIR / "eval" / "questions.txt"
    with open(questions_path, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]

    entries = load_kb_entries()
    results = [answer(q, use_cache=False, kb_entries=entries) for q in questions]
    out_path = BASE_DIR / "results_optimized.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
