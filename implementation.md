Goal: Build a governed AI workflow that ingests structured + unstructured data, uses Cortex for embeddings/summarization/classification, and uses an MCP server to pass context securely to an LLM toolchain.

What you build

Load: tickets.csv (structured) + SOPs.pdf/notes.txt (unstructured) into Snowflake stages/tables

Use Cortex to:

generate embeddings for doc chunks

summarize a ticket thread

classify ticket type + urgency

sentiment on user comments

Implement an MCP server (local) exposing tools:

search_docs(query) -> returns top-k chunks from Snowflake vector search

get_ticket(ticket_id) -> returns structured fields

write_recommendation(ticket_id, action) -> writes back to Snowflake (audit trail)

Evaluation: label 200 rows, report accuracy/F1 + latency + cost per 1k tickets

Deliverables

GitHub repo + README architecture diagram

Snowflake SQL scripts (tables, stages, UDF calls)

Minimal MCP server (Python)

Metrics report (F1, latency, cost)