
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from app.database import pool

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

# Starting point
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

# Ending points
workflow.add_edge("coding", END)
workflow.add_edge("email", END)
workflow.add_edge("general", END)

# Configure conversation memory
memory = PostgresSaver(pool)

# Compile graph with memory
graph = workflow.compile(
    checkpointer=memory
)
