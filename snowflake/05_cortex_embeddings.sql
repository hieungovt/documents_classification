-- =============================================================
-- 05_cortex_embeddings.sql  |  Embed DOC_CHUNKS via Cortex
-- =============================================================

USE WAREHOUSE AI_WH;
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- Backfill embeddings for all doc chunks (run once after 04_load_data.sql)
-- EMBED_TEXT_768 uses the 'e5-base-v2' model (768-dimensional output)
UPDATE DOC_CHUNKS
SET embedding = SNOWFLAKE.CORTEX.EMBED_TEXT_768('e5-base-v2', chunk_text)
WHERE embedding IS NULL;

-- Verify embeddings were generated
SELECT
    chunk_id,
    source_file,
    LEFT(chunk_text, 60) AS chunk_preview,
    ARRAY_SIZE(embedding::ARRAY) AS embedding_dim
FROM DOC_CHUNKS
ORDER BY chunk_id
LIMIT 10;
