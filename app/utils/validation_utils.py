from app.config.workflow_config import workflow_config
from app.states.state import MultiAgentState


def should_validate_response(
    state: MultiAgentState
) -> bool:

    if not workflow_config.VALIDATION_ENABLED:
        return False

    if state.get("status") != "completed":
        return False

    intent = state.get("intent", "")

    # Never automatically rewrite enterprise
    # operation results or approval responses.
    if intent == "enterprise":
        return False

    if intent in {"rag", "coding", "email"}:
        return True

    if intent == "general":
        return (
            workflow_config.VALIDATE_GENERAL_RESPONSES
        )

    return False