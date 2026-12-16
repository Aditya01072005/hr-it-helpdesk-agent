import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing")

mcp = FastMCP("HR-IT Helpdesk")

# Fixed employee identity for local demonstration
CURRENT_EMPLOYEE_ID = os.getenv("DEMO_EMPLOYEE_ID", "E102")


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


if __name__ == "__main__":
    mcp.run(transport="stdio")