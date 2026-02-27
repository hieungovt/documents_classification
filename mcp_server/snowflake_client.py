"""
mcp_server/snowflake_client.py
-------------------------------
Thin connection wrapper around snowflake-connector-python.
Provides execute_query and fetch_one helpers used by the MCP tools.
"""

from typing import Any
import snowflake.connector
from . import config


def _connect() -> snowflake.connector.SnowflakeConnection:
    return snowflake.connector.connect(
        account   = config.SNOWFLAKE_ACCOUNT,
        user      = config.SNOWFLAKE_USER,
        password  = config.SNOWFLAKE_PASSWORD,
        warehouse = config.SNOWFLAKE_WAREHOUSE,
        database  = config.SNOWFLAKE_DATABASE,
        schema    = config.SNOWFLAKE_SCHEMA,
    )


def execute_query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    """Execute a SQL statement and return all rows as a list of dicts."""
    with _connect() as conn:
        with conn.cursor(snowflake.connector.DictCursor) as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def execute_dml(sql: str, params: tuple = ()) -> int:
    """Execute a DML statement (INSERT/UPDATE/DELETE). Returns rowcount."""
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            conn.commit()
            return cur.rowcount
