"""
mcp_server/server.py
---------------------
Generic MCP tool server — stdio transport.
No Claude, Agentforce, or vendor-specific SDK required.

Exposes 3 tools:
  - search_docs(query)                    → top-5 doc chunks via vector search
  - get_ticket(ticket_id)                 → structured ticket row
  - write_recommendation(ticket_id, action) → audit write-back

Start with:
    python -m mcp_server.server
or:
    python mcp_server/server.py

Compatible with any MCP client that supports stdio transport
(Claude Desktop, Continue.dev, custom agents, CLI tools, etc.)
"""

from mcp.server.fastmcp import FastMCP

try:
    from . import snowflake_client as sf          # when run as a package
except ImportError:
    from mcp_server import snowflake_client as sf  # when run via run_server.py


# ── Server init ────────────────────────────────────────────────────────────
mcp = FastMCP("snowflake-support-tools")



# ── Tool 1: Semantic doc search ────────────────────────────────────────────
@mcp.tool(
    description=(
        "Search the internal knowledge base (SOPs and operational notes) "
        "using semantic vector similarity. Returns the top-5 most relevant "
        "document chunks for the given query. Use this to find policy "
        "information, escalation procedures, or known issue workarounds."
    )
)
def search_docs(query: str) -> list[dict]:
    """
    Embed the query via Cortex EMBED_TEXT_768 and return the top-5 chunks
    from DOC_CHUNKS using VECTOR_COSINE_SIMILARITY.

    Args:
        query: Natural language question or keywords to search for.

    Returns:
        List of dicts with keys: chunk_id, source_file, section,
        chunk_text, similarity (0.0–1.0).
    """
    rows = sf.execute_query(
        """
        SELECT
            chunk_id,
            source_file,
            section,
            chunk_text,
            VECTOR_COSINE_SIMILARITY(
                embedding,
                SNOWFLAKE.CORTEX.EMBED_TEXT_768('e5-base-v2', %s)
            ) AS similarity
        FROM DOC_CHUNKS
        WHERE embedding IS NOT NULL
        ORDER BY similarity DESC
        LIMIT %s
        """,
        params=(query, 5),
    )
    return [
        {
            "chunk_id":    row["CHUNK_ID"],
            "source_file": row["SOURCE_FILE"],
            "section":     row["SECTION"],
            "chunk_text":  row["CHUNK_TEXT"],
            "similarity":  round(float(row["SIMILARITY"]), 4),
        }
        for row in rows
    ]


# ── Tool 2: Get structured ticket ─────────────────────────────────────────
@mcp.tool(
    description=(
        "Retrieve a single customer support ticket by its ticket_id. "
        "Returns all structured fields including the AI-predicted category, "
        "urgency, sentiment, and the Cortex-generated summary."
    )
)
def get_ticket(ticket_id: str) -> dict:
    """
    Fetch a ticket row from the TICKETS table.

    Args:
        ticket_id: The unique ticket identifier (e.g. 'T042').

    Returns:
        Dict with ticket fields, or {'error': 'not found'} if missing.
    """
    rows = sf.execute_query(
        """
        SELECT
            ticket_id,
            subject,
            body,
            queue              AS true_category,
            language,
            sentiment_label    AS true_sentiment,
            summary,
            predicted_category,
            predicted_urgency,
            predicted_sentiment,
            baseline_category,
            loaded_at
        FROM TICKETS
        WHERE ticket_id = %s
        LIMIT 1
        """,
        params=(ticket_id.upper(),),
    )
    if not rows:
        return {"error": f"Ticket '{ticket_id}' not found."}
    row = rows[0]
    return {k.lower(): v for k, v in row.items()}


# ── Tool 3: Write recommendation (audit trail) ─────────────────────────────
@mcp.tool(
    description=(
        "Write a recommended action for a ticket to the RECOMMENDATIONS audit "
        "table. Use this after reviewing a ticket and deciding on next steps. "
        "The recommendation is persisted for compliance and review."
    )
)
def write_recommendation(ticket_id: str, action: str) -> str:
    """
    Insert a recommendation row for a given ticket.

    Args:
        ticket_id: The ticket to attach the recommendation to.
        action:    The recommended action text (free-form, max 2000 chars).

    Returns:
        Confirmation message with the ticket_id.
    """
    if not action or len(action.strip()) == 0:
        return "Error: action cannot be empty."
    if len(action) > 2000:
        action = action[:2000]

    sf.execute_dml(
        """
        INSERT INTO RECOMMENDATIONS (ticket_id, action, agent)
        VALUES (%s, %s, 'mcp_server')
        """,
        params=(ticket_id.upper(), action.strip()),
    )
    return f"Recommendation written for ticket {ticket_id.upper()}."


# ── Entry point ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # stdio transport — works with any MCP-compliant client
    mcp.run(transport="stdio")
