-- =============================================================
-- 03_tables.sql  |  Core Tables
-- =============================================================

USE WAREHOUSE AI_WH;
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- ---------------------------------------------------------------
-- TICKETS: Structured support ticket data (from Kaggle dataset)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS TICKETS (
    ticket_id          VARCHAR(20)   NOT NULL PRIMARY KEY,
    subject            VARCHAR(500),
    body               TEXT,
    queue              VARCHAR(50),                -- original label: account_access | billing | shipping | technical
    language           VARCHAR(10),               -- ISO 639-1 code: en, es, fr, de, pt, it
    sentiment_label    VARCHAR(20),               -- ground truth: positive | neutral | negative

    -- Cortex-generated fields (populated in 06_cortex_tasks.sql)
    summary            TEXT,
    predicted_category VARCHAR(50),              -- AI classification output
    predicted_urgency  VARCHAR(20),              -- AI urgency: low | medium | high | critical
    predicted_sentiment VARCHAR(20),             -- AI sentiment output
    baseline_category  VARCHAR(50),              -- Rule-based classification (for F1 comparison)

    loaded_at          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ---------------------------------------------------------------
-- DOC_CHUNKS: Unstructured docs chunked + embedded
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS DOC_CHUNKS (
    chunk_id     NUMBER AUTOINCREMENT PRIMARY KEY,
    source_file  VARCHAR(100),                   -- 'SOPs.txt' or 'notes.txt'
    section      VARCHAR(200),                   -- section header for traceability
    chunk_text   TEXT,                           -- raw text of the chunk
    embedding    VECTOR(FLOAT, 768),             -- Cortex EMBED_TEXT_768 output
    created_at   TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ---------------------------------------------------------------
-- RECOMMENDATIONS: Audit trail for LLM-generated actions
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS RECOMMENDATIONS (
    rec_id      NUMBER AUTOINCREMENT PRIMARY KEY,
    ticket_id   VARCHAR(20) REFERENCES TICKETS(ticket_id),
    action      TEXT,                            -- recommended action text
    agent       VARCHAR(100) DEFAULT 'mcp_server',
    created_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

SHOW TABLES;
