-- =============================================================
-- 01_setup.sql  |  Warehouse, Database, Schema
-- =============================================================

-- Create a dedicated Virtual Warehouse
CREATE WAREHOUSE IF NOT EXISTS AI_WH
  WAREHOUSE_SIZE = 'X-SMALL'
  AUTO_SUSPEND   = 60          -- suspend after 60 seconds of inactivity
  AUTO_RESUME    = TRUE
  INITIALLY_SUSPENDED = TRUE
  COMMENT = 'Warehouse for Cortex AI workflow';

USE WAREHOUSE AI_WH;

-- Create the Database
CREATE DATABASE IF NOT EXISTS AI_DB
  COMMENT = 'Governed AI workflow — multilingual support tickets + RAG docs';

USE DATABASE AI_DB;

-- Create the Schema
CREATE SCHEMA IF NOT EXISTS CORTEX_DEMO
  COMMENT = 'Cortex embeddings, classification, summarization, and RAG demo';

USE SCHEMA CORTEX_DEMO;
