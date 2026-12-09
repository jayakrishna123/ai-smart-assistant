from datetime import datetime, timedelta, timezone
from uuid import uuid4

from langgraph.types import interrupt
from langchain_core.messages import ToolMessage

from app.states.state import MultiAgentState
from app.config.workflow_config import workflow_config


# Prepare approval metadata
def approval_preparation_node(state: MultiAgentState):

    created_at = datetime.now(timezone.utc)

    expires_at = created_at + timedelta(
        minutes=workflow_config.APPROVAL_EXPIRY_MINUTES
    )

    return {
        "approval_id": str(uuid4()),
        "approval_created_at": created_at.isoformat(),
        "approval_expires_at": expires_at.isoformat()
    }


# Check approval expiration
def is_approval_expired(expires_at: str) -> bool:

    if not expires_at:
        return True

    try:
        expiry = datetime.fromisoformat(expires_at)

        if expiry.tzinfo is None:
            return True

        return datetime.now(timezone.utc) >= expiry

    except (ValueError, TypeError):
        return True


# Human approval
def approval_node(state: MultiAgentState):

    last_message = state["messages"][-1]

    tool_calls = last_message.tool_calls

    decision = interrupt({
        "type": "tool_approval",
        "message": "Approve the proposed tool execution?",
        "tool_calls": tool_calls,
        "approval_id": state.get("approval_id"),
        "created_at": state.get("approval_created_at"),
        "expires_at": state.get("approval_expires_at")
    })

    expired = is_approval_expired(
        state.get("approval_expires_at", "")
    )

    # Execute only when approved and not expired
    if decision is True and not expired:
        return {}

    # Determine rejection reason
    reason = (
        "Approval expired. Tool execution cancelled."
        if expired
        else "Tool execution rejected by user."
    )

    return {
        "messages": [
            ToolMessage(
                content=reason,
                tool_call_id=call["id"]
            )
            for call in tool_calls
        ],
        "status": "rejected"
    }