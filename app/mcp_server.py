"""MCP server: the only way the agent reaches employee data.

The client starts one server process per logged-in user and sets
HELPDESK_EMPLOYEE_ID. No tool can change it, so the LLM can choose whose record
to ask for but never who is asking. Row-Level Security decides what comes back.
"""
import os
from typing import Annotated, Any, Literal

import psycopg
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from psycopg.rows import dict_row
from pydantic import Field

DATABASE_URL = os.environ["DATABASE_URL"]
LOGGED_IN_ID = os.environ["HELPDESK_EMPLOYEE_ID"]

NO_ACCESS = "No record found, or you don't have access to it."

mcp = MCPServer("helpdesk", log_level="WARNING")


def query(sql, params, read_only=True):
    """Run one of the fixed queries below as the logged-in employee."""
    try:
        with psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5) as conn:
            conn.read_only = read_only
            # "true" limits the identity to this transaction.
            conn.execute("SELECT set_config('app.employee_id', %s, true)", (LOGGED_IN_ID,))
            return conn.execute(sql, params).fetchall()
    except psycopg.Error:
        # Don't pass database details back to the LLM.
        raise ToolError("The HR database is unavailable.") from None


@mcp.tool()
def get_leave_balance(employee_id: str | None = None) -> dict[str, Any]:
    """Get leave balances (casual, sick, earned) in days.

    Leave employee_id empty for the logged-in user. Only HR can see other employees.
    """
    target = employee_id or LOGGED_IN_ID
    rows = query(
        "SELECT leave_type, total, used, total - used AS remaining"
        " FROM leave_balances WHERE employee_id = %s ORDER BY leave_type",
        (target,),
    )
    # Same reply for "forbidden" and "doesn't exist", so IDs can't be guessed.
    return {"employee_id": target, "balances": rows} if rows else {"error": NO_ACCESS}


@mcp.tool()
def get_employee_profile(employee_id: str | None = None) -> dict[str, Any]:
    """Get an employee's name, department, email and phone.

    Leave employee_id empty for the logged-in user. Only HR can see other employees.
    """
    rows = query(
        "SELECT id, name, department, email, phone FROM employees WHERE id = %s",
        (employee_id or LOGGED_IN_ID,),
    )
    return rows[0] if rows else {"error": NO_ACCESS}


@mcp.tool()
def create_ticket(
    category: Literal["HR", "IT"], summary: Annotated[str, Field(min_length=5, max_length=200)]
) -> dict[str, Any]:
    """Create a helpdesk ticket for the logged-in user. Only call after they confirm."""
    # There is no employee_id argument, so a ticket can't be raised in someone else's name.
    rows = query(
        "INSERT INTO tickets (employee_id, category, summary) VALUES (%s, %s, %s)"
        " RETURNING id, category, summary",
        (LOGGED_IN_ID, category, summary),
        read_only=False,
    )
    return rows[0]


if __name__ == "__main__":
    mcp.run()  # stdio: talks only to the process that started it
