-- =============================================================
-- 02_stages.sql  |  Internal Named Stages
-- =============================================================

USE WAREHOUSE AI_WH;
USE DATABASE AI_DB;
USE SCHEMA CORTEX_DEMO;

-- Internal stage for structured CSV data (tickets)
-- NOTE: DIRECTORY is only for external stages — omitted here
CREATE OR REPLACE STAGE tickets_stage
  COMMENT = 'Stage for tickets.csv uploads';

-- Internal stage for unstructured document files (SOPs.txt, notes.txt)
CREATE OR REPLACE STAGE docs_stage
  COMMENT = 'Stage for SOP and notes text file uploads';

-- Verify both stages now exist (should show 2 rows)
SHOW STAGES IN SCHEMA CORTEX_DEMO;

-- -------------------------------------------------------------------------
-- After running this script, upload files via Snowflake UI or SnowSQL CLI:
--
--   PUT file://data/tickets.csv @tickets_stage AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
--   PUT file://data/SOPs.txt    @docs_stage    AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
--   PUT file://data/notes.txt   @docs_stage    AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
--
-- To verify files uploaded:
--   LIST @tickets_stage;
--   LIST @docs_stage;
-- -------------------------------------------------------------------------
