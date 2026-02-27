# How to Go Live on Snowflake — Zero-to-Running Guide

This guide walks you through everything from creating a free Snowflake account to having the full AI pipeline running. No prior Snowflake experience needed.

---

## What Is Snowflake?

Snowflake is a cloud database platform. Think of it like a very powerful Excel that lives in the cloud and can also run AI models (via **Snowflake Cortex**). You interact with it through a browser — no software to install on your computer (except for uploading files, which we will cover).

---

## Step 1 — Create a Free Snowflake Trial Account

1. Go to **[https://signup.snowflake.com](https://signup.snowflake.com)**
2. Fill in your name, email, and company (any name is fine for a personal trial)
3. Choose an edition: select **Enterprise** (required for Cortex AI functions)
4. Choose a cloud provider: **AWS** is recommended, region **US East (N. Virginia)**
5. Click **Continue** → verify your email → your account will be ready in ~2 minutes

> **Trial limits:** 400 Snowflake credits free for 30 days. Cortex AI tasks use these credits.
> The README states: *~500 Cortex credits/day available on the free trial tier.*

After signup you will receive an email with a link like:
```
https://app.snowflake.com/us-east-1/abc12345/
```
This is your **Snowflake account URL**. Save it — you will need the `abc12345` part (your **Account Identifier**).

---

## Step 2 — Find Your Account Identifier

Your Account Identifier is needed for the `.env` file later.

1. Log in to [app.snowflake.com](https://app.snowflake.com)
2. Click your name in the **bottom-left corner** → click **Account**
3. You will see a string like `abc12345.us-east-1` — that is your full account identifier

> For the `.env` file, use the full form: `abc12345.us-east-1`
> (include the region part after the dot)

---

## Step 3 — Fill In Your `.env` File

In your project folder `e:\documents_classification\`, copy `.env.example` to a new file called `.env`:

```powershell
# Run this in PowerShell from your project folder
Copy-Item .env.example .env
```

Then open `.env` in a text editor (Notepad, VS Code, etc.) and fill in your details:

```env
SNOWFLAKE_ACCOUNT=abc12345.us-east-1    # ← your account identifier from Step 2
SNOWFLAKE_USER=your_email@example.com   # ← the email you signed up with
SNOWFLAKE_PASSWORD=YourPassword123      # ← your Snowflake login password
SNOWFLAKE_WAREHOUSE=AI_WH               # ← leave as-is, the SQL will create this
SNOWFLAKE_DATABASE=AI_DB                # ← leave as-is
SNOWFLAKE_SCHEMA=CORTEX_DEMO            # ← leave as-is
```

> ⚠️ **Never commit `.env` to Git.** It contains your password. The `.gitignore` should exclude it.

---

## Step 4 — Install Python Dependencies

Open **PowerShell** in your project folder and run:

```powershell
cd e:\documents_classification
pip install -r requirements.txt
```

This installs:
- `snowflake-connector-python` — lets Python talk to Snowflake
- `mcp[cli]` — the MCP server framework
- `pandas`, `scikit-learn`, `numpy` — for evaluation

---

## Step 5 — Run the SQL Scripts in Snowflake (The Main Setup)

You will run 7 SQL files, in order, directly in the Snowflake browser editor.

### How to open the SQL editor

1. Log in to [app.snowflake.com](https://app.snowflake.com)
2. In the left sidebar, click **Worksheets** (looks like a document icon)
3. Click **+ Worksheet** (top right) to open a blank SQL editor

### Running each script

For each script below:
1. Open the `.sql` file in VS Code or Notepad (from `e:\documents_classification\snowflake\`)
2. **Select all the text** (Ctrl+A) and **copy** (Ctrl+C)
3. **Paste** into the Snowflake Worksheet
4. Click the **▶ Run All** button (top right of the worksheet)
5. Watch the bottom panel — green checkmarks = success, red = error

Run them **in this exact order:**

| Order | File | What It Does |
|---|---|---|
| 1 | `snowflake/01_setup.sql` | Creates the warehouse (compute), database, and schema |
| 2 | `snowflake/02_stages.sql` | Creates storage areas (called "stages") for your files |
| 3 | `snowflake/03_tables.sql` | Creates the three data tables |
| 4 | *(upload files first — see Step 6)* | |
| 5 | `snowflake/04_load_data.sql` | Loads tickets.csv + document chunks into tables |
| 6 | `snowflake/05_cortex_embeddings.sql` | Generates AI vector embeddings for all doc chunks |
| 7 | `snowflake/06_cortex_tasks.sql` | Runs AI classification, urgency, sentiment, summaries |
| 8 | `snowflake/07_vector_search.sql` | Creates the semantic search procedure |

> ⏱️ Scripts 05 and 06 will take **1–5 minutes** each because they call Cortex AI on every row. This is normal.

---

## Step 6 — Upload Your Data Files to Snowflake

After running scripts 01–03, you need to upload your files into the "stages" (cloud storage areas).

### Install SnowSQL (the Snowflake command-line tool)

1. Go to **[https://developers.snowflake.com/snowsql/](https://developers.snowflake.com/snowsql/)**
2. Download the Windows installer and run it
3. Open a **new** PowerShell window and verify: `snowsql --version`

### Upload the files

Run these commands in PowerShell from your project folder:

```powershell
cd e:\documents_classification

# Connect to Snowflake (replace with YOUR account + username)
snowsql -a abc12345.us-east-1 -u your_email@example.com

# You will be prompted for your password, then you'll see a "snowsql>" prompt
```

Once inside the `snowsql>` prompt, paste these commands one by one:

```sql
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

PUT file://data/tickets.csv @tickets_stage AUTO_COMPRESS=FALSE;
PUT file://data/SOPs.txt    @docs_stage    AUTO_COMPRESS=FALSE;
PUT file://data/notes.txt   @docs_stage    AUTO_COMPRESS=FALSE;
```

Each `PUT` command should show `UPLOADED` in green. Then type `!exit` to quit.

> **Alternative — Upload via Browser (no CLI needed):**
> 1. In Snowflake browser UI → **Data** (left sidebar) → **Databases** → `AI_DB` → `CORTEX_DEMO` → **Stages**
> 2. Click `TICKETS_STAGE` → click **+ Files** → upload `data/tickets.csv`
> 3. Click `DOCS_STAGE` → upload both `data/SOPs.txt` and `data/notes.txt`

After uploading, go back to Snowflake Worksheets and run scripts **04 → 07**.

---

## Step 7 — Verify Everything Loaded Correctly

In a Snowflake Worksheet, run these quick checks:

```sql
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- Should show 200 rows
SELECT COUNT(*) FROM TICKETS;

-- Should show row counts per category
SELECT queue, COUNT(*) FROM TICKETS GROUP BY queue;

-- Should show ~36 doc chunks
SELECT COUNT(*) FROM DOC_CHUNKS;

-- Should show non-null embeddings (after script 05 runs)
SELECT COUNT(*) FROM DOC_CHUNKS WHERE embedding IS NOT NULL;

-- Should show AI predictions (after script 06 runs)
SELECT ticket_id, queue, predicted_category, predicted_urgency
FROM TICKETS LIMIT 10;
```

---

## Step 8 — Start the MCP Server

With your `.env` file filled in, start the MCP server using the root-level entry point:

```powershell
cd e:\documents_classification
python run_server.py
```

> ⚠️ Do **not** run `python mcp_server/server.py` directly — it will fail with a relative import error.
> Always use `python run_server.py` from the project root.

You should see no output (stdio servers wait silently for a client to connect). If there is a Python error, the most common causes are:

| Error | Fix |
|---|---|
| `ImportError: attempted relative import` | Use `python run_server.py` instead of running server.py directly |
| `ModuleNotFoundError: mcp` | Run `pip install "mcp[cli]"` |
| `250001 (08001): Failed to connect` | Check your `.env` — wrong account ID or password |
| `002003 (42S02): Table TICKETS not found` | Run SQL scripts 01–03 first |

---

## Step 9 — Run Evaluation Against Live Snowflake

Open `evaluate/evaluate.py` and change line 40:

```python
# Change this:
USE_SNOWFLAKE = False

# To this:
USE_SNOWFLAKE = True
```

Then run:

```powershell
python evaluate/evaluate.py
```

This will pull the actual `predicted_category` values from Snowflake (populated by script 06) and compute real F1 scores. Results are written to `evaluate/metrics_report.json`.


> **Optional — Connect an LLM Agent:** The MCP server is compatible with any MCP-compliant client via stdio transport.
> A ready-to-run Gemini example is in `gemini_agent.py` (requires `GEMINI_API_KEY` in `.env`).


---



## Troubleshooting Quick Reference

| Symptom | Likely Cause | Fix |
|---|---|---|
| `002043: SQL compilation error` on script 06 | Cortex not enabled on your account | Ensure you signed up with **Enterprise** edition |
| Script 05 runs forever | Normal — embedding 36 rows takes 1–3 min | Wait it out |
| `PUT` command says permission denied | File path format | Use forward slashes, e.g. `file://data/tickets.csv` |
| `KeyError: SNOWFLAKE_ACCOUNT` | `.env` not found | Make sure `.env` exists and `python-dotenv` is installed |
| MCP server crashes with import error | Wrong Python env | Activate the env where you ran `pip install` |

---

## Cost Monitoring

To check how many Cortex credits you have used:

1. Snowflake UI → **Admin** (left sidebar) → **Cost Management**
2. Click **Consumption** → filter by Service Type = **Snowflake Cortex**

> The trial gives you ~400 credits. Running scripts 05+06 on 200 tickets uses roughly **2–5 credits total** — well within the trial budget.
