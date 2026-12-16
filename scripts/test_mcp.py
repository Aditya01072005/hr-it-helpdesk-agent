import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main():

    server = StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "mcp_server" / "server.py")]
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:

            await session.initialize()

            print("MCP connection successful")

            tools = await session.list_tools()

            print("\nAvailable tools:")

            for tool in tools.tools:
                print("-", tool.name)

            tests = [
                ("get_leave_balance", "E102"),
                ("get_employee_info", "E102"),
                ("get_it_assets", "E102"),
                ("get_leave_balance", "E101"),
            ]

            for tool_name, employee_id in tests:

                print(f"\nTesting: {tool_name} ({employee_id})")

                result = await session.call_tool(
                    tool_name,
                    arguments={"employee_id": employee_id}
                )

                if result.isError:
                    print("Tool execution failed")

                for item in result.content:
                    if item.type == "text":
                        print(item.text)


if __name__ == "__main__":
    asyncio.run(main())