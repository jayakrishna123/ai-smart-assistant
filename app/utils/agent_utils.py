from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage
)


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
