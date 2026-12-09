from langgraph.graph import (
    StateGraph,
    START,
    END
)

from langgraph.prebuilt import ToolNode

from langchain_core.messages import ToolMessage

from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver
)

from app.database.database import async_pool
from app.llm.llm import llm

from app.mcp.client import get_mcp_tools
from app.tools.tools import create_support_ticket

from app.states.state import MultiAgentState

from app.nodes.supervisor import (
    supervisor_node,
    route_supervisor
)

from app.nodes.specialized_agents import (
    general_agent,
    rag_agent,
    create_enterprise_agent,
    rejected_operation
)

from app.nodes.response_validator import (
    response_validator_node
)

from app.nodes.self_correction import (
    self_correction_node
)

from app.utils.validation_utils import (
    should_validate_response
)

from app.config.workflow_config import (
    workflow_config
)
# Explicitly permitted MCP read tools
from app.nodes.finalize_response import (
    finalize_response_node,
    validation_failed_node
)
from app.nodes.approval import (
    approval_node,
    approval_preparation_node
)

READ_TOOLS = {
    "calculate",
    "current_datetime",
    "employee_lookup",
    "employee_leave_balance",
    "document_search",
    "support_ticket_lookup"
}


# State-changing tools

WRITE_TOOLS = {
    "create_support_ticket"
}


def route_enterprise(state: MultiAgentState):

    last_message = state["messages"][-1]

    tool_calls = getattr(
        last_message,
        "tool_calls",
        []
    )

    if not tool_calls:
        return END

    if any(
        call["name"] in WRITE_TOOLS
        for call in tool_calls
    ):
        return "approval"

    return "tools"


def route_approval(state: MultiAgentState):

    last_message = state["messages"][-1]

    if isinstance(last_message, ToolMessage):
        return "rejected"

    return "tools"

def route_after_agent(state: MultiAgentState):

    if should_validate_response(state):
        return "response_validator"

    return END


def route_after_validation(state: MultiAgentState):

    if state.get("validation_passed", False):
        return "finalize_response"

    errors = state.get("validation_errors", [])

    if "VALIDATION_SERVICE_UNAVAILABLE" in errors:
        return "validation_failed"

    attempts = state.get("correction_attempts", 0)

    if attempts < workflow_config.MAX_CORRECTION_ATTEMPTS:
        return "self_correction"

    return "validation_failed"

async def build_multi_agent_graph():

    # Shared persistent memory

    memory = AsyncPostgresSaver(async_pool)

    await memory.setup()

    # Discover existing MCP tools

    discovered_tools = await get_mcp_tools()

    mcp_tools = [
        tool
        for tool in discovered_tools
        if tool.name in READ_TOOLS
    ]

    # Reuse existing approved write tool

    enterprise_tools = [
        *mcp_tools,
        create_support_ticket
    ]

    enterprise_llm = llm.bind_tools(
        enterprise_tools
    )

    enterprise_agent = create_enterprise_agent(
        enterprise_llm
    )

    # Initialize workflow

    workflow = StateGraph(MultiAgentState)

    # Register supervisor

    workflow.add_node(
        "supervisor",
        supervisor_node
    )

    # Register specialized agents

    workflow.add_node(
        "general_agent",
        general_agent
    )

    workflow.add_node(
        "rag_agent",
        rag_agent
    )

    workflow.add_node(
        "enterprise_agent",
        enterprise_agent
    )

    # Register tools

    workflow.add_node(
        "tools",
        ToolNode(
            enterprise_tools,
            handle_tool_errors=True
        )
    )

    # Register human approval

    workflow.add_node(
        "approval",
        approval_node
    )
    workflow.add_node(
        "approval_preparation",
        approval_preparation_node
    )
    workflow.add_edge(
        "approval_preparation",
        "approval"
    )

    workflow.add_node(
        "rejected",
        rejected_operation
    )

    # Entry point

    workflow.add_edge(
        START,
        "supervisor"
    )

    # Intelligent routing

    workflow.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "general_agent": "general_agent",
            "rag_agent": "rag_agent",
            "enterprise_agent": "enterprise_agent"
        }
    )

    # General and RAG completion

    workflow.add_conditional_edges(
        "general_agent",
        route_after_agent,
        {
            "response_validator": "response_validator",
            END: END
        }
    )

    workflow.add_conditional_edges(
        "rag_agent",
        route_after_agent,
        {
            "response_validator": "response_validator",
            END: END
        }
    )

    # Enterprise tool routing

    workflow.add_conditional_edges(
        "enterprise_agent",
        route_enterprise,
        {
            "approval": "approval_preparation",
            "tools": "tools",
            END: END
        }
    )

    # Approval routing

    workflow.add_conditional_edges(
        "approval",
        route_approval,
        {
            "tools": "tools",
            "rejected": "rejected"
        }
    )

    # Return tool results to enterprise agent

    workflow.add_edge(
        "tools",
        "enterprise_agent"
    )

    workflow.add_edge(
        "rejected",
        END
    )

    # Part 8 - Self-Correcting Workflow Nodes

    workflow.add_node(
        "response_validator",
        response_validator_node
    )

    workflow.add_node(
        "self_correction",
        self_correction_node
    )

    workflow.add_node(
        "finalize_response",
        finalize_response_node
    )

    workflow.add_node(
        "validation_failed",
        validation_failed_node
    )
    workflow.add_conditional_edges(
        "response_validator",
        route_after_validation,
        {
            "finalize_response": "finalize_response",
            "self_correction": "self_correction",
            "validation_failed": "validation_failed"
        }
    )

    workflow.add_edge(
        "self_correction",
        "response_validator"
    )

    workflow.add_edge(
        "validation_failed",
        "finalize_response"
    )

    workflow.add_edge(
        "finalize_response",
        END
    )



    return workflow.compile(
        checkpointer=memory
    )