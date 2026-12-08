from langchain_core.tools import tool
from datetime import datetime, timezone
from app.services.employee_service import find_employee
from app.retrieval.retriever import retrieve_documents
from typing import Literal
from app.services.ticket_service import create_ticket, get_ticket
from typing import Annotated
from langchain_core.tools import InjectedToolCallId

@tool
def calculator(
    first_number: float,
    second_number: float,
    operation: str
) -> str:
    """Perform addition, subtraction,
    multiplication or division."""

    if operation == "add":
        return str(first_number + second_number)

    if operation == "subtract":
        return str(first_number - second_number)

    if operation == "multiply":
        return str(first_number * second_number)

    if operation == "divide":

        if second_number == 0:
            return "Error: Cannot divide by zero."

        return str(first_number / second_number)

    return "Error: Unsupported operation."


@tool
def get_current_datetime() -> str:
    """Return the current date and time in UTC."""

    return datetime.now(timezone.utc).isoformat()


@tool
def get_employee_details(employee_id: str) -> dict:
    """Retrieve employee details using an employee ID."""

    employee = find_employee(employee_id)

    if not employee:
        return {
            "status": "error",
            "message": "Employee not found"
        }

    return {
        "status": "success",
        "employee_id": employee["employee_id"],
        "name": employee["name"],
        "department": employee["department"],
        "designation": employee["designation"]
    }


@tool
def get_leave_balance(employee_id: str) -> dict:
    """Retrieve available leave balances for an employee."""

    employee = find_employee(employee_id)

    if not employee:
        return {
            "status": "error",
            "message": "Employee not found"
        }

    return {
        "status": "success",
        "employee_id": employee["employee_id"],
        "name": employee["name"],
        "annual_leave": employee["annual_leave_balance"],
        "sick_leave": employee["sick_leave_balance"],
        "casual_leave": employee["casual_leave_balance"]
    }


@tool
def search_company_documents(question: str) -> dict:
    """Search company documents for policies,
    employee benefits, leave rules and enterprise information."""

    documents = retrieve_documents(
        question=question,
        strategy="hybrid",
        k=3
    )

    if not documents:
        return {
            "status": "not_found",
            "documents": []
        }

    return {
        "status": "success",
        "documents": [
            {
                "content": doc.page_content,
                "file_name": doc.metadata.get("source"),
                "page_number": doc.metadata.get("page_number")
            }
            for doc in documents
        ]
    }


@tool
def create_support_ticket(
    employee_id: str,
    subject: str,
    description: str,
    priority: Literal["low", "medium", "high"] = "medium"
) -> dict:
    """Create an IT support ticket for an employee.
    Requires explicit human approval before execution."""

    return create_ticket(
        employee_id=employee_id,
        subject=subject,
        description=description,
        priority=priority
    )


@tool
def get_support_ticket(ticket_id: int) -> dict:
    """Retrieve support ticket details using its ticket ID."""

    return get_ticket(ticket_id)

@tool
def create_support_ticket(
    employee_id: str,
    subject: str,
    description: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    priority: Literal["low", "medium", "high"] = "medium"
) -> dict:
    """Create an IT support ticket after human approval."""

    return create_ticket(
        employee_id=employee_id,
        subject=subject,
        description=description,
        priority=priority,
        request_id=tool_call_id
    )
