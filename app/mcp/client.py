
import sys
import asyncio
import os

from langchain_mcp_adapters.client import (
    MultiServerMCPClient
)


# Configure MCP server connection
client = MultiServerMCPClient({
    "enterprise": {
        "command": sys.executable,
        "args": ["-m", "app.mcp.server"],
        "transport": "stdio",
        "env": os.environ.copy()
    }
})

# Discover available MCP tools
async def get_mcp_tools():
    return await client.get_tools()


# Test all MCP tools
async def test_mcp():

    tools = await get_mcp_tools()

    tool_map = {
        tool.name: tool
        for tool in tools
    }

    print("\nAvailable MCP tools:")

    for name in tool_map:
        print("-", name)

    tests = [
        (
            "calculate",
            {
                "first_number": 125,
                "second_number": 48,
                "operation": "multiply"
            }
        ),
        (
            "current_datetime",
            {}
        ),
        (
            "employee_lookup",
            {
                "employee_id": "EMP001"
            }
        ),
        (
            "employee_leave_balance",
            {
                "employee_id": "EMP002"
            }
        ),
        (
            "document_search",
            {
                "question": "What is the annual leave policy?"
            }
        ),
        (
            "support_ticket_lookup",
            {
                "ticket_id": 1
            }
        )
    ]

    for tool_name, arguments in tests:

        print("\n" + "=" * 60)
        print("Testing:", tool_name)
        print("Arguments:", arguments)

        try:
            result = await tool_map[tool_name].ainvoke(
                arguments
            )

            print("Result:", result)

        except Exception as error:
            print("Error:", error)


if __name__ == "__main__":
    asyncio.run(test_mcp())
