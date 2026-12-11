from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage
)
import json

def build_agent_response(
    result: dict,
    thread_id: str
):

    messages = result.get("messages", [])

    tools_used = []

    for message in reversed(messages):

        if isinstance(message, HumanMessage):
            break

        if isinstance(message, ToolMessage):

            if message.name:
                tools_used.append(message.name)

    tools_used = list(
        dict.fromkeys(reversed(tools_used))
    )

    interrupts = result.get("__interrupt__", [])

    if interrupts:

        return {
            "thread_id": thread_id,
            "status": "approval_required",
            "answer": None,
            "approval": interrupts[0].value,
            "tools_used": tools_used
        }

    last_message = messages[-1] if messages else None

    if isinstance(last_message, ToolMessage):

        return {
            "thread_id": thread_id,
            "status": "rejected",
            "answer": "Tool execution rejected by user.",
            "approval": None,
            "tools_used": tools_used
        }

    answer = (
        last_message.text
        if isinstance(last_message, AIMessage)
        else ""
    )

    return {
        "thread_id": thread_id,
        "status": "completed",
        "answer": answer,
        "approval": None,
        "tools_used": tools_used
    }
def extract_created_tickets(messages):

    tickets = {}

    for message in messages:

        if not isinstance(message, ToolMessage):
            continue

        if message.name != "create_support_ticket":
            continue

        if getattr(message, "status", None) == "error":
            continue

        try:

            result = json.loads(message.text)

            if not isinstance(result, dict):
                continue

            if result.get("status") != "success":
                continue

            ticket_id = result.get("ticket_id")

            if type(ticket_id) is not int or ticket_id <= 0:
                continue

            fields = (
                "employee_id",
                "subject",
                "priority"
            )

            if not all(
                isinstance(result.get(field), str)
                for field in fields
            ):
                continue

            tickets[ticket_id] = {
                "ticket_id": ticket_id,
                "employee_id": result["employee_id"],
                "subject": result["subject"],
                "priority": result["priority"]
            }

        except (ValueError, TypeError):
            continue

    return list(tickets.values())