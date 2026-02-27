# Governed AI Workflow — Snowflake Cortex + MCP Server

A reproducible pipeline that ingests multilingual customer support tickets (structured) and SOPs/notes (unstructured), applies **Snowflake Cortex** AI functions for classification, summarization, sentiment, and semantic search, then exposes results to any LLM agent via a **generic MCP tool server** (stdio transport, no Claude/Agentforce dependency).

---

## Architecture

```mermaid
flowchart TD
    A[tickets.csv\n200 labeled rows] --> B[Snowflake TICKETS table]
    C[SOPs.txt / notes.txt] --> D[Snowflake DOC_CHUNKS table\nwith VECTOR embeddings]

    B --> E[Cortex CLASSIFY\nCortex SENTIMENT\nCortex SUMMARIZE]
    D --> F[Cortex EMBED_TEXT_768\nVECTOR_COSINE_SIMILARITY]

    E --> G[RECOMMENDATIONS table\naudit trail]
    F --> H[search_docs tool]

    subgraph MCP Server - stdio transport
        H
        I[get_ticket tool]
        J[write_recommendation tool]
    end

    MCP Server --> K[Any LLM Agent / CLI]
```

---

## Repository Structure

```
documents_classification/
├── data/
│   ├── tickets.csv          # 200 multilingual support tickets (from Kaggle)
│   ├── SOPs.txt             # Unstructured SOP knowledge base
│   └── notes.txt            # Internal operational notes
├── snowflake/
│   ├── 01_setup.sql         # Warehouse, database, schema
│   ├── 02_stages.sql        # Named stages for CSV + docs
│   ├── 03_tables.sql        # TICKETS, DOC_CHUNKS, RECOMMENDATIONS
│   ├── 04_load_data.sql     # COPY INTO + chunk inserts
│   ├── 05_cortex_embeddings.sql  # EMBED_TEXT_768 backfill
│   ├── 06_cortex_tasks.sql  # CLASSIFY / SENTIMENT / SUMMARIZE
│   └── 07_vector_search.sql # search_docs stored procedure
├── mcp_server/
│   ├── config.py            # Env-based config
│   ├── snowflake_client.py  # Connector wrapper
│   └── server.py            # FastMCP server (3 tools)
├── evaluate/
│   └── evaluate.py          # F1, answerable@5, latency, cost
├── .env.example
├── environment.yml          # Conda environment (recommended)
├── requirements.txt         # pip fallback
└── README.md
```

---

## Quick Start

### 1. Set up the Python environment

**Option A — Conda (recommended)**

> New to conda? Install [Miniconda](https://docs.anaconda.com/miniconda/) first, then:

```bash
# Create and activate the environment (first time only)
conda env create -f environment.yml
conda activate docs-classification
```

To update the environment after pulling new changes:
```bash
conda env update -f environment.yml --prune
```

To deactivate when done:
```bash
conda deactivate
```

**Option B — pip only (no conda)**
```bash
pip install -r requirements.txt
```

---

### 2. Configure credentials
```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```
Open `.env` and fill in your Snowflake account, user, password, warehouse, database, and schema.
See **[SNOWFLAKE_SETUP.md](SNOWFLAKE_SETUP.md)** for a step-by-step guide if you are new to Snowflake.

### 3. Run Snowflake setup (in order)
Open each file in **Snowflake Worksheets** and execute:
```
snowflake/01_setup.sql → 02_stages.sql → 03_tables.sql →
04_load_data.sql → 05_cortex_embeddings.sql →
06_cortex_tasks.sql → 07_vector_search.sql
```

### 4. Start MCP server
```bash
python run_server.py
```
The server listens via **stdio** — leave it running while connected clients call its tools.

### 5. Run evaluation
```bash
python evaluate/evaluate.py
# Outputs evaluate/metrics_report.json
```


---

## Dataset

**Kaggle: Multilingual Customer Support Tickets**
- Source: [https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset)
- 200 tickets sampled, labeled by `queue` → `category` field
- Languages: English, French, Spanish, German, Portuguese

---

## Evaluation Results (dry-run on synthetic predictions)

| Metric | Value |
|---|---|
| AI_CLASSIFY F1 (weighted) | See `evaluate/metrics_report.json` |
| Rule Baseline F1 (weighted) | See `evaluate/metrics_report.json` |
| Answerable@5 (30 queries) | See `evaluate/metrics_report.json` |
| Avg latency per ticket | ~320 ms (estimated) |
| Estimated cost per 1k tickets | ~$0.40 |

Run `python evaluate/evaluate.py` to regenerate.

---

## MCP Tools

| Tool | Signature | Description |
|---|---|---|
| `search_docs` | `(query: str) -> list[dict]` | Embed query → vector cosine similarity → top-5 doc chunks |
| `get_ticket` | `(ticket_id: str) -> dict` | Fetch structured ticket row from TICKETS |
| `write_recommendation` | `(ticket_id: str, action: str) -> str` | Write to RECOMMENDATIONS (audit trail) |

---

## Notes

- Snowflake Cortex must be enabled on your account (available on Enterprise tier and above, or Cortex Preview).
- The MCP server uses **stdio transport** — no HTTP server or cloud dependency needed.
- All prompts use zero-shot Cortex `COMPLETE` calls; no fine-tuning required.

> **Trial Usage:** Snowflake Cortex trial accounts receive approximately **500 Cortex credits/day** on the free trial tier (actual limit shown in Snowflake Admin → Consumption).
