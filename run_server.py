"""
run_server.py — Root-level entry point for the MCP server.

Always start the server with this file from the project root:

    python run_server.py

This avoids the relative-import error that occurs when running
`python mcp_server/server.py` directly.
"""

import sys
import os

# Ensure the project root is first on the path
sys.path.insert(0, os.path.dirname(__file__))

from mcp_server.server import mcp

if __name__ == "__main__":
    mcp.run(transport="stdio")
