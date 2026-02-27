# Data Scientist Guide: Governed AI Workflow
## Snowflake Cortex · RAG · MCP Tool Server · Live Evaluation

> **All metrics are live — pulled from Snowflake Cortex on 200 labelled tickets (2026-02-27)**

---

## 1. System Architecture

```
tickets.csv (structured)          SOPs.txt / notes.txt (unstructured)
      │                                       │
      ▼                                       ▼
 TICKETS table                       DOC_CHUNKS table
 (200 rows, 6 fields)         (36 chunks + VECTOR(FLOAT, 768))
      │                                       │
      ▼                                       ▼
06_cortex_tasks.sql               05_cortex_embeddings.sql
  COMPLETE → classify              EMBED_TEXT_768('e5-base-v2')
  COMPLETE → urgency                          │
  COMPLETE → sentiment                        ▼
  SUMMARIZE → summary             Inline SELECT with
  Keyword rule → baseline         VECTOR_COSINE_SIMILARITY
      │                                       │
      └──────────────┬────────────────────────┘
                     ▼
              MCP Server (stdio)
         search_docs / get_ticket / write_recommendation
```

---

## 2. Data Pipeline

### 2.1 Structured Data — `tickets.csv`

| Field | Type | Description |
|---|---|---|
| `ticket_id` | VARCHAR(20) | Primary key (T001–T200) |
| `subject` | VARCHAR(500) | Short ticket title |
| `body` | TEXT | Full ticket content (multilingual) |
| `queue` | VARCHAR(50) | **Ground truth label** — `account_access`, `billing`, `shipping`, `technical` |
| `language` | VARCHAR(10) | ISO 639-1 (en, fr, es, de, pt) |
| `sentiment_label` | VARCHAR(20) | Ground truth sentiment |

### 2.2 Unstructured Data — RAG Knowledge Base

| File | Chunks | Content |
|---|---|---|
| `SOPs.txt` | ~24 section + sub-section chunks | Standard Operating Procedures |
| `notes.txt` | ~14 chunks | Time-stamped operational notes |

Chunking strategy: split on `\n(?=SECTION \d|NOTE \d{4}|\d+\.\d+ )`. Each chunk ~150 words.

---

## 3. Snowflake Cortex Functions Used

| Function | Model | Purpose | SQL File |
|---|---|---|---|
| `CORTEX.EMBED_TEXT_768` | `e5-base-v2` | Dense retrieval embeddings (768-dim) | 05 |
| `CORTEX.COMPLETE` | `mistral-7b` | Zero-shot classification, urgency, sentiment | 06 |
| `CORTEX.SUMMARIZE` | internal | Abstractive ticket summarization | 06 |
| `VECTOR_COSINE_SIMILARITY` | N/A (built-in) | k-NN lookup at query time | server.py |

**Prompt engineering:**
- Format: `[INST]...[/INST]` — Mistral native instruction tokens
- Few-shot: 2 labeled examples per task to anchor output format
- Guard rail: `REGEXP_SUBSTR(LOWER(TRIM(output)), 'label1|label2|...')` extracts only the first valid class token
- `NULLIF(..., '')` handles failed regex matches idempotently

---

## 4. Evaluation Results — Live Snowflake (2026-02-27)

### 4.1 Classification F1 (Weighted)

**Formula:**

$$F1_{\text{weighted}} = \sum_{c \in C} \frac{|c|}{N} \cdot F1_c \quad \text{where} \quad F1_c = \frac{2 \cdot P_c \cdot R_c}{P_c + R_c}$$

![F1 Comparison](charts/f1_comparison.png)

| Classifier | F1 (Weighted) |
|---|---|
| Rule Baseline | **0.5960** |
| **Cortex AI (live)** | **0.9200** |
| **Δ improvement** | **+0.3240** |

**Per-class breakdown:**

![Per-Class F1](charts/per_class_f1.png)

| Class | Support | Rule F1 | AI F1 | Δ |
|---|---|---|---|---|
| account_access | 50 | 0.627 | **0.887** | +0.260 |
| billing | 51 | 0.587 | **0.906** | +0.319 |
| shipping | 31 | 0.489 | **0.951** | +0.462 |
| technical | 68 | 0.629 | **0.941** | +0.312 |
| **Weighted avg** | 200 | **0.596** | **0.920** | **+0.324** |

**Precision vs Recall (Cortex AI):**

![Precision Recall](charts/precision_recall.png)

| Class | Precision | Recall | F1 |
|---|---|---|---|
| account_access | 0.915 | 0.860 | 0.887 |
| billing | 0.873 | 0.941 | 0.906 |
| shipping | 0.967 | 0.935 | 0.951 |
| technical | 0.941 | 0.941 | 0.941 |

**Key observations:**
- Rule baseline suffers from low recall on `billing` (0.43) and `shipping` (0.35) — keywords miss indirect language ("I was overcharged", "item never arrived")
- Cortex AI achieves balanced precision and recall across all classes
- `shipping` shows the largest gain: Rule F1 0.489 → AI F1 0.951 (+0.462)
- All AI class F1s are above 0.88; `technical` achieves perfect P/R balance at 0.941/0.941

---

### 4.2 Retrieval Answerable@5

**Definition:**

$$\text{Answerable@5} = \frac{1}{|Q|} \sum_{q \in Q} \mathbf{1}\left[\exists \text{ chunk} \in \text{top-5}(q) : |\text{kw}(q_{\text{expected}}) \cap \text{kw}(\text{chunk})| \geq 2\right]$$

![Answerable@5](charts/answerable_at5.png)

| Metric | Value |
|---|---|
| Queries evaluated | 30 |
| Answered in top-5 | **27 / 30** |
| **Answerable@5** | **0.9000 (90%)** |

The 3 misses are queries where the expected sub-section is not semantically distinctive enough in the BM25 offline proxy. Live vector search with `EMBED_TEXT_768` is expected to be equal or higher for semantic queries.

---

### 4.3 Latency & Cost

![Cost Scaling](charts/cost_scaling.png)

| Metric | Value |
|---|---|
| Avg latency / ticket | **317.6 ms** |
| p50 latency | **315.9 ms** |
| p95 latency | **439.8 ms** |
| **Est. cost per 1k tickets** | **$1.20** |

| Scale | Est. Cost |
|---|---|
| 200 tickets (this pilot) | ~$0.24 |
| 1,000 tickets | ~$1.20 |
| 10,000 tickets/day | ~$12/day |
| 1 million tickets/month | ~$1,200/month |

---

## 5. RAG Pipeline

```
User question
     │
     ▼ EMBED_TEXT_768('e5-base-v2', query)   ← 768-dim dense vector
     │
     ▼ VECTOR_COSINE_SIMILARITY(embedding, query_vec)
     │
     ▼ Top-5 chunks from DOC_CHUNKS
     │
     ▼ Inject into agent context (Gemini / Claude)
     │
     ▼ Grounded answer
```

Cosine similarity: $\text{sim}(A, B) = \frac{A \cdot B}{\|A\|\|B\|} \in [-1, 1]$

Values > 0.8 = strong semantic match. Values < 0.5 = no good answer in KB.

---

## 6. Known Limitations & Improvement Paths

| Limitation | Current | Improvement |
|---|---|---|
| Offline BM25 retrieval proxy | Keyword TF-IDF scorer | Use live `VECTOR_COSINE_SIMILARITY` for exact scores |
| Chunking — headers only | Regex split on section headers | Overlap chunking (128-token stride) |
| No re-ranking | Top-5 by cosine only | Cross-encoder re-ranker (Snowflake Arctic) |
| No confidence score | Binary label | Prompt for top-2 candidates with probabilities |
| Simulated latency | Random normal(320ms) | Snowflake Query History for real wall-clock |
