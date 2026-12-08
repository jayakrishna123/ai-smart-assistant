
from contextlib import asynccontextmanager
from mcp.server.fastmcp import FastMCP

from app.database.database import pool

from app.tools.tools import (
    calculator,
    get_current_datetime,
    get_employee_details,
    get_leave_balance,
    search_company_documents,
    get_support_ticket
)


# PostgreSQL connection lifecycle
@asynccontextmanager
async def server_lifespan(server: FastMCP):

    pool.open()

    try:
        pool.wait()
        yield {}

    finally:
        pool.close()


# Initialize MCP server
mcp = FastMCP(
    "Enterprise AI Assistant",
    lifespan=server_lifespan
)


# Tool 1: Calculator
@mcp.tool()
def calculate(
    first_number: float,
    second_number: float,
    operation: str
) -> str:
    """Perform addition, subtraction, multiplication or division."""

    return calculator.invoke({
        "first_number": first_number,
        "second_number": second_number,
        "operation": operation
    })


# Tool 2: Current date and time
@mcp.tool()
def current_datetime() -> str:
    """Return the current date and time in UTC."""

    return get_current_datetime.invoke({})


# Tool 3: Employee details
@mcp.tool()
def employee_lookup(employee_id: str) -> dict:
    """Retrieve employee information from PostgreSQL."""

    return get_employee_details.invoke({
        "employee_id": employee_id
    })


# Tool 4: Employee leave balance
@mcp.tool()
def employee_leave_balance(employee_id: str) -> dict:
    """Retrieve current employee leave balances."""

    return get_leave_balance.invoke({
        "employee_id": employee_id
    })


# Tool 5: RAG document search
@mcp.tool()
def document_search(question: str) -> dict:
    """Search company policies and enterprise documents."""

    return search_company_documents.invoke({
        "question": question
    })


# Tool 6: Support ticket lookup
@mcp.tool()
def support_ticket_lookup(ticket_id: int) -> dict:
    """Retrieve an existing IT support ticket."""

    return get_support_ticket.invoke({
        "ticket_id": ticket_id
    })


# Start MCP server
if __name__ == "__main__":
    mcp.run(transport="stdio")
