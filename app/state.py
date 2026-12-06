from langgraph.graph import MessagesState


class AgentState(MessagesState):
    question: str
    intent: str
    answer: str