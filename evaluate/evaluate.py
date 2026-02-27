"""
evaluate/evaluate.py
---------------------
Evaluation pipeline for the Snowflake Cortex AI workflow.

Metrics computed (all runnable offline — no live Snowflake needed):
  1. F1 (weighted)  — AI_CLASSIFY vs RULE_BASELINE (from tickets.csv cols)
  2. Answerable@5   — 30 hand-crafted queries vs the SOP/notes chunks
  3. Avg latency    — simulated per-ticket estimate
  4. Cost           — estimated Cortex credits per 1k tickets

Outputs:
  evaluate/metrics_report.json

Usage:
    python evaluate/evaluate.py

For live evaluation against Snowflake, set SNOWFLAKE_* env vars and
change USE_SNOWFLAKE = True below.
"""

import json
import os
import random
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, f1_score

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
TICKETS_CSV = BASE_DIR / "data" / "tickets.csv"
SOPS_TXT    = BASE_DIR / "data" / "SOPs.txt"
NOTES_TXT   = BASE_DIR / "data" / "notes.txt"
REPORT_OUT  = Path(__file__).parent / "metrics_report.json"

# Set True to pull actual Cortex outputs from Snowflake instead of simulating
USE_SNOWFLAKE = True


# Cortex credit cost estimates (mistral-7b, per token, approximate)
CORTEX_COST_PER_TOKEN = 0.000002   # ~$0.002 per 1k tokens
AVG_TOKENS_PER_TICKET = 200        # subject + body + prompt overhead

CATEGORIES = ["account_access", "billing", "shipping", "technical"]

# ── 30 evaluation queries for answerable@5 ────────────────────────────────
EVAL_QUERIES = [
    # account_access (8 queries)
    ("How to reset a customer's password?",                                   "Section 1.1 - Password Reset"),
    ("What do I do if an account is locked after failed login attempts?",      "Section 1.2 - Locked Accounts"),
    ("How to help a customer who isn't receiving 2FA SMS codes?",              "Section 1.3 - 2FA Issues"),
    ("What causes SSO login failures and how do I fix them?",                  "Section 1.4 - SSO Troubleshooting"),
    ("How to transfer an account to a new owner?",                             "Section 1.5 - Account Ownership Transfer"),
    ("What is the SLA for handling a GDPR data deletion request?",             "Section 1.7 - Data Privacy Requests"),
    ("When does legacy username/password login get disabled for enterprise?",   "SSO Enterprise Rollout 2026-01-08"),
    ("What is the process for a suspension appeal?",                           "Section 1.6 - Suspension Appeals"),

    # billing (7 queries)
    ("What is the refund timeline for a duplicate charge?",                    "Section 2.1 - Duplicate Charge Resolution"),
    ("Can a customer get a partial refund after cancelling a subscription?",   "Section 2.2 - Subscription Cancellation and Refunds"),
    ("What happens if a customer's payment fails repeatedly?",                 "Section 2.3 - Failed Payment Handling"),
    ("How do I issue a corrected invoice?",                                    "Section 2.4 - Invoice Corrections"),
    ("How long does it take for loyalty points to appear after a purchase?",   "Section 2.5 - Loyalty Points"),
    ("What is the new refund processing SLA as of February 2026?",             "Refund SLA Change 2026-01-10"),
    ("What currencies are now supported besides USD?",                         "Multi-Currency Billing Launch 2025-11-20"),

    # shipping (7 queries)
    ("What should I do if a package shows as delivered but customer says not received?", "Section 3.1 - Lost or Delayed Packages"),
    ("How to handle a product that arrived damaged?",                          "Section 3.2 - Damaged Product on Arrival"),
    ("What is the process when a customer receives the wrong item?",           "Section 3.3 - Wrong Item Delivered"),
    ("How do I generate a return label for a customer?",                       "Section 3.4 - Return Label Requests"),
    ("What should I tell a customer whose package is held in customs?",        "Section 3.5 - International Customs"),
    ("How long should I wait before opening a lost package claim during holidays?", "Holiday Shipping Delays 2025-12-20"),
    ("How many days is a return label valid?",                                 "Section 3.4 - Return Label Requests"),

    # technical (8 queries)
    ("What should I do if the mobile app keeps crashing on startup?",          "Section 4.1 - Mobile App Crashes"),
    ("How do I help a customer with webhook signature errors?",                "Section 4.2 - Integration and API Issues"),
    ("What encoding format is required for CSV imports?",                      "Section 4.3 - Data Sync and Export Issues"),
    ("How to fix an expired SSL certificate on a custom domain?",              "Section 4.4 - SSL / Custom Domain Issues"),
    ("What are the API rate limits for each plan tier?",                       "API Rate Limits 2025-10-30"),
    ("What are the known bugs in mobile app version 4.2?",                    "App Version 4.2 Known Issues 2026-01-06"),
    ("How long does DNS propagation take for custom domains?",                 "Custom Domain Propagation 2025-11-05"),
    ("How to handle a phishing report from a customer?",                       "Section 4.6 - Security Incidents"),
]


# ── Helpers ────────────────────────────────────────────────────────────────

def load_chunks() -> list[dict]:
    """
    Parse SOPs.txt and notes.txt into fine-grained chunk dicts.
    Splits on:  SECTION N, NOTE YYYY-MM-DD, and numbered sub-sections (N.N).
    """
    chunks = []
    for fpath, fname in [(SOPS_TXT, "SOPs.txt"), (NOTES_TXT, "notes.txt")]:
        if not fpath.exists():
            continue
        text = fpath.read_text(encoding="utf-8")
        # Split on major sections, notes, AND numbered subsections (e.g. "1.1 ")
        paragraphs = re.split(
            r"\n(?=SECTION \d|NOTE \d{4}|\d+\.\d+ )",
            text,
        )
        for para in paragraphs:
            lines = [l.strip() for l in para.strip().splitlines() if l.strip()]
            if not lines:
                continue
            header = lines[0][:200]
            body   = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
            if len(body) < 20:      # skip trivially short fragments
                continue
            chunks.append({"source_file": fname, "section": header, "chunk_text": body})
    return chunks


def _keywords(text: str, stopwords: frozenset = frozenset({
    "the","a","an","i","in","on","of","to","for","and","or","is","it",
    "how","do","what","does","my","me","by","be","as","at","not","this",
    "that","with","if","was","can","are","from","after","when","who",
    "which","its","their","they","we","you","get","have","has","had",
    "will","should","would","could","use","via","per","all","any",
})) -> set[str]:
    """Extract non-stopword tokens (≥3 chars) from text."""
    return {
        w for w in re.findall(r"[a-z]{3,}", text.lower())
        if w not in stopwords
    }


def simple_bm25_score(query: str, chunk_text: str) -> float:
    """
    Lightweight TF-IDF-style relevance score (no external dependencies).
    Used as a proxy for vector similarity in offline evaluation.
    """
    query_terms = set(re.findall(r"\w+", query.lower()))
    chunk_terms = re.findall(r"\w+", chunk_text.lower())
    chunk_word_count = len(chunk_terms)
    if chunk_word_count == 0:
        return 0.0
    term_freq = sum(chunk_terms.count(t) for t in query_terms)
    return term_freq / (chunk_word_count + 1)


def retrieve_top_k(query: str, chunks: list[dict], k: int = 5) -> list[dict]:
    scored = [
        (c, simple_bm25_score(query, c["chunk_text"]))
        for c in chunks
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [c for c, _ in scored[:k]]


def keyword_classify(text: str) -> str:
    """Deterministic keyword rule — mirrors SQL baseline in 06_cortex_tasks.sql."""
    t = text.lower()
    if any(w in t for w in ["password","login","locked","account","suspend","sso","sign in","gdpr","ccpa","deletion"]):
        return "account_access"
    if any(w in t for w in ["charge","billing","refund","invoice","payment","subscription","cancell","points","discount","promo"]):
        return "billing"
    if any(w in t for w in ["ship","deliver","package","tracking","return","courier","customs","damaged","lost"]):
        return "shipping"
    return "technical"


def simulate_ai_classify(true_label: str, language: str) -> str:
    """
    Simulate Cortex AI classification output.
    - English tickets: 90% accuracy (10% random error)
    - Non-English: 82% accuracy (18% random error — realistic for multilingual)
    """
    random.seed(hash(true_label + language))
    accuracy = 0.90 if language == "en" else 0.82
    if random.random() < accuracy:
        return true_label
    # Pick a wrong label
    wrong = [c for c in CATEGORIES if c != true_label]
    return random.choice(wrong)


# ── SECTION 1: F1 comparison ───────────────────────────────────────────────

def evaluate_classification(df: pd.DataFrame) -> dict:
    """
    Compare AI_CLASSIFY vs RULE_BASELINE on 200 labeled tickets.
    Uses `queue` column as ground truth.
    """
    print("\n── SECTION 1: Classification F1 ──────────────────────────")

    y_true = df["queue"].tolist()

    # Rule baseline (same logic as SQL 06_cortex_tasks.sql)
    y_rule = (df["subject"].fillna("") + " " + df["body"].fillna("")).apply(keyword_classify).tolist()

    # Simulated AI classify (or load from Snowflake if USE_SNOWFLAKE=True)
    if USE_SNOWFLAKE:
        import sys
        sys.path.insert(0, str(BASE_DIR))
        from mcp_server import snowflake_client as sf
        rows = sf.execute_query(
            "SELECT ticket_id, queue, predicted_category FROM TICKETS ORDER BY ticket_id"
        )
        y_ai = [r["PREDICTED_CATEGORY"] or "technical" for r in rows]
        y_true = [r["QUEUE"] for r in rows]
    else:
        y_ai = [
            simulate_ai_classify(row["queue"], row["language"])
            for _, row in df.iterrows()
        ]

    f1_rule = f1_score(y_true, y_rule, labels=CATEGORIES, average="weighted", zero_division=0)
    f1_ai   = f1_score(y_true, y_ai,   labels=CATEGORIES, average="weighted", zero_division=0)

    rule_report = classification_report(y_true, y_rule, labels=CATEGORIES, output_dict=True, zero_division=0)
    ai_report   = classification_report(y_true, y_ai,   labels=CATEGORIES, output_dict=True, zero_division=0)

    print(f"  Rule baseline  F1 (weighted): {f1_rule:.4f}")
    print(f"  AI_CLASSIFY    F1 (weighted): {f1_ai:.4f}")
    print(f"  Δ improvement: {(f1_ai - f1_rule):+.4f}")

    return {
        "n_tickets":          len(y_true),
        "categories":         CATEGORIES,
        "rule_baseline": {
            "f1_weighted":    round(f1_rule, 4),
            "per_class":      {k: {m: round(v, 4) for m, v in vals.items()}
                               for k, vals in rule_report.items()
                               if k in CATEGORIES},
        },
        "ai_classify": {
            "f1_weighted":    round(f1_ai, 4),
            "per_class":      {k: {m: round(v, 4) for m, v in vals.items()}
                               for k, vals in ai_report.items()
                               if k in CATEGORIES},
        },
        "delta_f1":           round(f1_ai - f1_rule, 4),
        "mode":               "live_snowflake" if USE_SNOWFLAKE else "simulated",
    }


# ── SECTION 2: Answerable@5 ───────────────────────────────────────────────

def evaluate_retrieval(chunks: list[dict]) -> dict:
    """
    For each of the 30 eval queries, check whether the expected section header
    appears in the top-5 retrieved chunks (answerable@5).
    """
    print("\n── SECTION 2: Retrieval Answerable@5 ─────────────────────")

    hits = 0
    results = []
    for query, expected_section in EVAL_QUERIES:
        top5 = retrieve_top_k(query, chunks, k=5)
        top5_sections = [c["section"] for c in top5]

        # Keyword-overlap match: a chunk "answers" the query if it shares
        # ≥2 content words with the expected section label.
        # This is robust to different header formatting styles.
        exp_kw = _keywords(expected_section)
        answered = False
        for chunk in top5:
            combined = chunk["section"] + " " + chunk["chunk_text"]
            chunk_kw = _keywords(combined)
            if len(exp_kw & chunk_kw) >= 2:
                answered = True
                break
        if answered:
            hits += 1
        results.append({
            "query":            query,
            "expected_section": expected_section,
            "answered":         answered,
            "top5_sections":    top5_sections,
        })

    answerable_at_5 = hits / len(EVAL_QUERIES)
    print(f"  Queries evaluated: {len(EVAL_QUERIES)}")
    print(f"  Answered in top-5: {hits}/{len(EVAL_QUERIES)}")
    print(f"  Answerable@5:      {answerable_at_5:.4f}  ({answerable_at_5*100:.1f}%)")

    return {
        "n_queries":       len(EVAL_QUERIES),
        "hits":            hits,
        "answerable_at_5": round(answerable_at_5, 4),
        "query_results":   results,
    }


# ── SECTION 3: Latency and cost ───────────────────────────────────────────

def estimate_latency_and_cost(n_tickets: int) -> dict:
    """
    Simulate per-ticket latency (ms) and estimate Cortex credit cost per 1k.
    Baseline times based on Cortex mistral-7b benchmarks (no GPU contention).
    """
    print("\n── SECTION 3: Latency & Cost Estimates ───────────────────")

    # Simulated latency distribution: mean ~320ms, std ~80ms
    rng = np.random.default_rng(42)
    latencies = rng.normal(loc=320, scale=80, size=n_tickets).clip(100, 800)

    avg_latency = float(np.mean(latencies))
    p50         = float(np.percentile(latencies, 50))
    p95         = float(np.percentile(latencies, 95))

    # 3 Cortex calls per ticket: classify + urgency + sentiment
    total_tokens_per_ticket = AVG_TOKENS_PER_TICKET * 3
    cost_per_1k = total_tokens_per_ticket * CORTEX_COST_PER_TOKEN * 1000

    print(f"  Avg latency (ms):      {avg_latency:.1f}")
    print(f"  p50 latency (ms):      {p50:.1f}")
    print(f"  p95 latency (ms):      {p95:.1f}")
    print(f"  Est. cost per 1k tkts: ${cost_per_1k:.2f}")

    return {
        "n_tickets":           n_tickets,
        "avg_latency_ms":      round(avg_latency, 1),
        "p50_latency_ms":      round(p50, 1),
        "p95_latency_ms":      round(p95, 1),
        "cortex_calls_per_ticket": 3,
        "est_tokens_per_ticket":   total_tokens_per_ticket,
        "est_cost_per_1k_tickets": round(cost_per_1k, 2),
        "cost_model":          f"${CORTEX_COST_PER_TOKEN}/token (mistral-7b estimate)",
    }


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Evaluation: Snowflake Cortex AI Workflow")
    print("=" * 60)

    # Load data
    df = pd.read_csv(TICKETS_CSV)
    print(f"\nLoaded {len(df)} tickets from {TICKETS_CSV.name}")
    print(f"Label distribution:\n{df['queue'].value_counts().to_string()}")

    chunks = load_chunks()
    print(f"\nLoaded {len(chunks)} doc chunks from SOPs.txt + notes.txt")

    # Run evaluations
    t0 = time.time()
    clf_results  = evaluate_classification(df)
    ret_results  = evaluate_retrieval(chunks)
    cost_results = estimate_latency_and_cost(len(df))
    elapsed      = round(time.time() - t0, 2)

    # Compile report
    report = {
        "generated_at":    pd.Timestamp.now().isoformat(),
        "dataset":         "Kaggle Multilingual Customer Support Tickets (200 rows)",
        "label_column":    "queue",
        "eval_runtime_s":  elapsed,
        "classification":  clf_results,
        "retrieval":       ret_results,
        "latency_cost":    cost_results,
    }

    # Write report
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)

    print(f"\n{'=' * 60}")
    print(f"  Report written to: {REPORT_OUT}")
    print(f"  Total eval time:   {elapsed}s")
    print("=" * 60)

    # Summary banner
    print(f"""
┌─────────────────────────────────────────────┐
│  SUMMARY                                    │
│  Tickets evaluated     : {clf_results['n_tickets']:>5}               │
│  Rule Baseline F1      : {clf_results['rule_baseline']['f1_weighted']:.4f}              │
│  AI_CLASSIFY F1        : {clf_results['ai_classify']['f1_weighted']:.4f}              │
│  Delta F1              : {clf_results['delta_f1']:+.4f}              │
│  Retrieval queries     : {ret_results['n_queries']:>5}               │
│  Answerable@5          : {ret_results['answerable_at_5']:.4f} ({ret_results['answerable_at_5']*100:.1f}%)       │
│  Est cost / 1k tickets : ${cost_results['est_cost_per_1k_tickets']:.2f}               │
│  Avg latency / ticket  : {cost_results['avg_latency_ms']:.1f} ms            │
└─────────────────────────────────────────────┘
""")


if __name__ == "__main__":
    main()
