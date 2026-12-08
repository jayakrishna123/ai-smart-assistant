from langgraph.types import interrupt
from langchain_core.messages import ToolMessage
from langgraph.graph import MessagesState


def approval_node(state: MessagesState):

    last_message = state["messages"][-1]

    tool_calls = last_message.tool_calls

    decision = interrupt({
        "type": "tool_approval",
        "message": "Approve the proposed tool execution?",
        "tool_calls": tool_calls
    })

    if decision is True:
        return {}

    return {
        "messages": [
            ToolMessage(
                content="Tool execution rejected by user.",
                tool_call_id=call["id"]
            )
            for call in tool_calls
        ]
    }
