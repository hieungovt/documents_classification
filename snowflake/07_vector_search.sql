-- =============================================================
-- 07_vector_search.sql  |  Vector Search Query
-- =============================================================
-- NOTE: The stored procedure approach has known syntax issues
-- across Snowflake editions. The MCP server runs this query
-- inline using parameterized SQL instead of CALL.
-- =============================================================

USE WAREHOUSE AI_WH;
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- ---------------------------------------------------------------
-- Direct vector search query (run as-is to test manually).
-- Replace 'How do I reset a password?' with your own query.
-- ---------------------------------------------------------------
SELECT
    chunk_id,
    source_file,
    section,
    LEFT(chunk_text, 200)                         AS chunk_preview,
    VECTOR_COSINE_SIMILARITY(
        embedding,
        SNOWFLAKE.CORTEX.EMBED_TEXT_768('e5-base-v2', 'How do I reset a password?')
    )                                             AS similarity
FROM DOC_CHUNKS
WHERE embedding IS NOT NULL
ORDER BY similarity DESC
LIMIT 5;

-- ---------------------------------------------------------------
-- Smoke tests — paste each block one at a time and run
-- ---------------------------------------------------------------

-- Test 1: password reset
SELECT chunk_id, source_file, section,
    VECTOR_COSINE_SIMILARITY(embedding,
        SNOWFLAKE.CORTEX.EMBED_TEXT_768('e5-base-v2', 'How do I reset a customer password?')
    ) AS similarity
FROM DOC_CHUNKS WHERE embedding IS NOT NULL
ORDER BY similarity DESC LIMIT 5;

-- Test 2: refund timeline
SELECT chunk_id, source_file, section,
    VECTOR_COSINE_SIMILARITY(embedding,
        SNOWFLAKE.CORTEX.EMBED_TEXT_768('e5-base-v2', 'What is the refund timeline for duplicate charges?')
    ) AS similarity
FROM DOC_CHUNKS WHERE embedding IS NOT NULL
ORDER BY similarity DESC LIMIT 5;

-- Test 3: lost package
SELECT chunk_id, source_file, section,
    VECTOR_COSINE_SIMILARITY(embedding,
        SNOWFLAKE.CORTEX.EMBED_TEXT_768('e5-base-v2', 'How to handle a lost package?')
    ) AS similarity
FROM DOC_CHUNKS WHERE embedding IS NOT NULL
ORDER BY similarity DESC LIMIT 5;
