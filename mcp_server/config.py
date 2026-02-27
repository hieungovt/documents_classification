"""
mcp_server/config.py
--------------------
Loads Snowflake connection parameters from environment variables.
Copy .env.example to .env and fill in your credentials.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (works regardless of cwd)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path, override=False)

SNOWFLAKE_ACCOUNT   = os.environ.get("SNOWFLAKE_ACCOUNT", "")
SNOWFLAKE_USER      = os.environ.get("SNOWFLAKE_USER", "")
SNOWFLAKE_PASSWORD  = os.environ.get("SNOWFLAKE_PASSWORD", "")
SNOWFLAKE_WAREHOUSE = os.environ.get("SNOWFLAKE_WAREHOUSE", "AI_WH")
SNOWFLAKE_DATABASE  = os.environ.get("SNOWFLAKE_DATABASE", "AI_DB")
SNOWFLAKE_SCHEMA    = os.environ.get("SNOWFLAKE_SCHEMA",   "CORTEX_DEMO")

def validate():
    """Call this before connecting to Snowflake to catch missing credentials early."""
    missing = [k for k, v in {
        "SNOWFLAKE_ACCOUNT":  SNOWFLAKE_ACCOUNT,
        "SNOWFLAKE_USER":     SNOWFLAKE_USER,
        "SNOWFLAKE_PASSWORD": SNOWFLAKE_PASSWORD,
    }.items() if not v]
    if missing:
        raise EnvironmentError(
            f"Missing Snowflake credentials in .env: {', '.join(missing)}\n"
            f"Copy .env.example to .env and fill in the values."
        )

