"""Open an MCP session for one logged-in employee."""
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

PROJECT_DIR = Path(__file__).resolve().parent.parent


def helpdesk_session(employee_id):
    """employee_id must come from the login, never from the LLM or the chat text.

    Usage: async with helpdesk_session("E101") as session: ...
    """
    return Client(
        StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            cwd=PROJECT_DIR,
            # Only what the server needs: no admin URL and no Gemini key.
            env={
                "DATABASE_URL": os.environ["DATABASE_URL"],
                "HELPDESK_EMPLOYEE_ID": employee_id,
            },
        )
    )
