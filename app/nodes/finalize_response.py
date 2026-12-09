from langchain_core.messages import (
    AIMessage,
    HumanMessage
)

from app.states.state import MultiAgentState


def finalize_response_node(
    state: MultiAgentState
):

    answer = state.get("answer", "")

    messages = state.get("messages", [])

    for message in reversed(messages):

        if isinstance(message, HumanMessage):
            break

        if isinstance(message, AIMessage):

            if not message.tool_calls and message.id:

                return {
                    "messages": [
                        AIMessage(
                            content=answer,
                            id=message.id
                        )
                    ]
                }

    return {
        "messages": [
            AIMessage(content=answer)
        ]
    }


def validation_failed_node(
    state: MultiAgentState
):

    answer = (
        "I could not verify the generated answer "
        "after multiple validation attempts. "
        "Please try again or provide more details."
    )

    return {
        "answer": answer,
        "sources": [],
        "status": "completed",
        "validation_passed": False
    }