from langchain_core.messages import (
    HumanMessage,
    AIMessage
)

from app.utils.agent_utils import build_agent_response


def conversation_messages(messages):

    return [
        message
        for message in messages
        if (
            isinstance(message, HumanMessage)
            or (
                isinstance(message, AIMessage)
                and not message.tool_calls
            )
        )
    ]


def multi_agent_config(thread_id: str):

    return {
        "configurable": {
            "thread_id": f"multi:{thread_id}"
        },
        "recursion_limit": 30
    }


def has_pending_approval(snapshot):

    return any(
        task.name == "approval"
        and task.interrupts
        for task in snapshot.tasks
    )


def build_multi_agent_response(result, thread_id):

    response = build_agent_response(
        result,
        thread_id
    )

    if response["status"] != "approval_required":

        response["status"] = result.get(
            "status",
            "completed"
        )

    return {
        **response,
        "question": result.get("question", ""),
        "intent": result.get("intent", ""),
        "agent": result.get("agent", ""),
        "sources": result.get("sources", []),
        "search_question": (
            result.get("search_question") or None
        )
    }

def current_turn_messages(messages):

    for index in range(len(messages) - 1, -1, -1):

        if isinstance(messages[index], HumanMessage):

            return messages[index:]

    return messages

def initialize_workflow_state():

    return {
        "correction_attempts": 0,
        "validation_passed": None,
        "validation_feedback": "",
        "validation_errors": [],
        "retry_count": 0,
        "last_error": "",
        "fallback_used": False,
        "approval_created_at": "",
        "approval_expires_at": "",
        "approval_id": "",
        "idempotency_key": "",
        "retrieved_context": ""
    }