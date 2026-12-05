from langgraph.graph import StateGraph, START, END

from app.state import AgentState
from app.nodes import (
    classify_intent,
    coding_node,
    email_node,
    general_node
)


def route_intent(state: AgentState):
    return state["intent"]


workflow = StateGraph(AgentState)

# Register nodes
workflow.add_node("classifier", classify_intent)
workflow.add_node("coding", coding_node)
workflow.add_node("email", email_node)
workflow.add_node("general", general_node)

# Start workflow
workflow.add_edge(START, "classifier")

# Conditional routing
workflow.add_conditional_edges(
    "classifier",
    route_intent,
    {
        "coding": "coding",
        "email": "email",
        "general": "general"
    }
)

# End workflow
workflow.add_edge("coding", END)
workflow.add_edge("email", END)
workflow.add_edge("general", END)

# Compile graph
graph = workflow.compile()