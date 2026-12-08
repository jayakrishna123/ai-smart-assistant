
from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.checkpoint.postgres import (
    PostgresSaver
)

from app.database.database import pool
from app.states.state import AgentState

from app.nodes.nodes import (
    classify_intent,
    coding_node,
    email_node,
    general_node,
    rag_node
)


def route_intent(state: AgentState):

    return state["intent"]


workflow = StateGraph(AgentState)

workflow.add_node("classifier", classify_intent)
workflow.add_node("coding", coding_node)
workflow.add_node("email", email_node)
workflow.add_node("general", general_node)
workflow.add_node("rag", rag_node)

workflow.add_edge(START, "classifier")

workflow.add_conditional_edges(
    "classifier",
    route_intent,
    {
        "coding": "coding",
        "email": "email",
        "general": "general",
        "rag": "rag"
    }
)

workflow.add_edge("coding", END)
workflow.add_edge("email", END)
workflow.add_edge("general", END)
workflow.add_edge("rag", END)

memory = PostgresSaver(pool)

graph = workflow.compile(
    checkpointer=memory
)
