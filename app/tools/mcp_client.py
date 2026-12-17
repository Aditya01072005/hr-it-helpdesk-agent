import json
import os
import sys
from pathlib import Path
import re

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.tickets import TicketCreate, TicketResult, current_employee

SERVER = Path(__file__).resolve().parents[2] / "mcp_server" / "server.py"
TOOLS = {
    "leave": "get_leave_balance",
    "assets": "get_it_assets",
    "designation": "get_employee_info",
    "department": "get_employee_info",
    "joining_date": "get_employee_info",
}


async def fetch_record(field: str, identity: str) -> dict:
    return await _call_tool(TOOLS[field], {"employee_id": identity}, identity)


async def create_ticket(request: TicketCreate) -> TicketResult:
    data = await _call_tool("create_ticket", request.model_dump(), current_employee())
    return TicketResult.model_validate(data)


async def get_ticket_status(ticket_id: int) -> TicketResult | None:
    data = await _call_tool("get_ticket_status", {"ticket_id": ticket_id}, current_employee())
    if data == {"error": "not_found"}:
        return None
    result = TicketResult.model_validate(data)
    if result.ticket_id != ticket_id:
        raise RuntimeError("Unexpected ticket")
    return result


async def _call_tool(name: str, arguments: dict, identity: str) -> dict:
    server = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER)],
        env={
            "DEMO_EMPLOYEE_ID": identity,
            **(
                {"DATABASE_URL": os.environ["DATABASE_URL"]}
                if os.getenv("DATABASE_URL")
                else {}
            ),
        },
    )
    with open(os.devnull, "w") as errors:
        async with stdio_client(server, errlog=errors) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(name, arguments=arguments)
                if result.isError:
                    raise RuntimeError("Tool failed")
                data = result.structuredContent
                if data is None:
                    data = json.loads(result.content[0].text)
                if name == "get_ticket_status" and data == {"error": "not_found"}:
                    return data
                if not isinstance(data, dict) or "error" in data:
                    raise RuntimeError("Record unavailable")
                return data


def format_record(
    field: str,
    data: dict,
    question: str = ""
) -> str:
    if field == "leave":
        return (
            f"You have {data['total_leave']} leave days left "
            f"({data['annual_leave']} annual, {data['sick_leave']} sick, "
            f"{data['casual_leave']} casual)."
        )
    if field == "assets":
        assets = data["assets"]

        requested_types = set(
            re.findall(
                r"\b(laptop|monitor|keyboard|mouse|desktop)s?\b",
                question.lower()
            )
        )

        if requested_types:
            assets = [
                item for item in assets
                if item["asset_type"].lower() in requested_types
            ]

        if not assets:
            return "No matching devices are assigned to you."

        return "\n".join(
            f"{item['asset_type']} - {item['model']} ({item['status']})"
            for item in assets
        )
    verb = "was" if field == "joining_date" else "is"
    return f"Your {field.replace('_', ' ')} {verb} {data[field]}."
