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