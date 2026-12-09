from langgraph.graph import MessagesState


class AgentState(MessagesState):
    question: str
    intent: str
    answer: str
    sources: list[dict]
    search_question: str



class MultiAgentState(AgentState):

    agent: str
    status: str

    # Part 8 - Self-Correction

    correction_attempts: int
    validation_passed: bool | None
    validation_feedback: str
    validation_errors: list[str]

    # Workflow Recovery

    retry_count: int
    last_error: str

    # Model Fallback

    fallback_used: bool

    # Approval Safety

    approval_created_at: str
    approval_expires_at: str
    approval_id: str

    # Operation Safety

    idempotency_key: str
    retrieved_context: str