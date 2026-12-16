import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from app.tickets import TicketCreate, TicketResult, current_employee

load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing")

class HelpdeskMCP(FastMCP):
    async def call_tool(self, name, arguments):
        # FastMCP can silently discard extra arguments during coercion.
        if name == "create_ticket" and set(arguments) != set(TicketCreate.model_fields):
            return {"error": "Invalid ticket request."}
        if name == "get_ticket_status" and (
            set(arguments) != {"ticket_id"} or type(arguments["ticket_id"]) is not int
        ):
            return {"error": "Invalid ticket request."}
        return await super().call_tool(name, arguments)


mcp = HelpdeskMCP("HR-IT Helpdesk")

# Fixed employee identity for local demonstration
CURRENT_EMPLOYEE_ID = current_employee()


def get_connection():
    return psycopg.connect(
        DATABASE_URL,
        connect_timeout=10,
        row_factory=dict_row,
        options="-c default_transaction_read_only=on"
    )


def authorized(employee_id: str) -> bool:
    return employee_id.strip().upper() == CURRENT_EMPLOYEE_ID


@mcp.tool()
def get_leave_balance(employee_id: str) -> dict:
    """Retrieve the authorized employee's remaining leave balances."""

    employee_id = employee_id.strip().upper()

    if not authorized(employee_id):
        return {"error": "Access denied."}

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT annual_leave, sick_leave, casual_leave
                FROM helpdesk.leave_balances
                WHERE employee_id = %s
            """, (employee_id,))

            result = cur.fetchone()

    if not result:
        return {"error": "Employee record not found."}

    result["total_leave"] = (
        result["annual_leave"]
        + result["sick_leave"]
        + result["casual_leave"]
    )

    return result


@mcp.tool()
def get_employee_info(employee_id: str) -> dict:
    """Retrieve authorized employee work information."""

    employee_id = employee_id.strip().upper()

    if not authorized(employee_id):
        return {"error": "Access denied."}

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT department, designation, joining_date
                FROM helpdesk.employees
                WHERE employee_id = %s
            """, (employee_id,))

            result = cur.fetchone()

    if not result:
        return {"error": "Employee record not found."}

    result["joining_date"] = str(result["joining_date"])

    return result


@mcp.tool()
def get_it_assets(employee_id: str) -> dict:
    """Retrieve company devices assigned to an authorized employee."""

    employee_id = employee_id.strip().upper()

    if not authorized(employee_id):
        return {"error": "Access denied."}

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT asset_type, model, status
                FROM helpdesk.it_assets
                WHERE employee_id = %s
                ORDER BY asset_type
            """, (employee_id,))

            assets = cur.fetchall()

    return {
        "assets": assets,
        "count": len(assets)
    }


def get_write_connection():
    return psycopg.connect(DATABASE_URL, connect_timeout=10, row_factory=dict_row)


@mcp.tool()
def create_ticket(category: str, subject: str, description: str) -> dict:
    """Create an HR or IT ticket for the current employee."""
    try:
        request = TicketCreate(category=category, subject=subject, description=description)
    except ValueError:
        return {"error": "Invalid ticket request."}
    try:
        with get_write_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                INSERT INTO helpdesk.tickets (employee_id, category, subject, description)
                VALUES (%s, %s, %s, %s)
                RETURNING ticket_id, category, status
            """, (CURRENT_EMPLOYEE_ID, request.category, request.subject, request.description))
            return TicketResult.model_validate(cur.fetchone()).model_dump()
    except Exception:
        return {"error": "Ticket service unavailable."}


@mcp.tool()
def get_ticket_status(ticket_id: int) -> dict:
    """Look up a ticket belonging to the current employee."""
    if type(ticket_id) is not int or not 0 < ticket_id <= 2147483647:
        return {"error": "Invalid ticket request."}
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""
                SELECT ticket_id, category, status FROM helpdesk.tickets
                WHERE ticket_id = %s AND employee_id = %s
            """, (ticket_id, CURRENT_EMPLOYEE_ID))
            row = cur.fetchone()
            if not row:
                return {"error": "not_found"}
            return TicketResult.model_validate(row).model_dump()
    except Exception:
        return {"error": "Ticket service unavailable."}


if __name__ == "__main__":
    mcp.run(transport="stdio")
