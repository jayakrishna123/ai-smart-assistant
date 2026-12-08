
from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END
)

from langgraph.prebuilt import ToolNode
from langchain_core.messages import (
    SystemMessage,
    ToolMessage
)

from app.llm.llm import llm
from app.graphs.graph import memory
from app.nodes.approval import approval_node

from app.tools.tools import (
    calculator,
    get_current_datetime,
    get_employee_details,
    get_leave_balance,
    search_company_documents,
    create_support_ticket,
    get_support_ticket
)


agent_tools = [
    calculator,
    get_current_datetime,
    get_employee_details,
    get_leave_balance,
    search_company_documents,
    create_support_ticket,
    get_support_ticket
]

agent_llm = llm.bind_tools(agent_tools)

WRITE_TOOLS = {
    "create_support_ticket"
}


def call_agent(state: MessagesState):

    system_message = SystemMessage(
        content="""
            Always retrieve current employee information
        and leave balances using the available tools.

        Do not rely on previous conversation values
        for information that may have changed.

        Never report a successful database operation
        unless the tool confirms success.

        If a tool returns an error, explain the error
        clearly without inventing results.
        """
    )

    response = agent_llm.invoke(
        [system_message, *state["messages"]]
    )

    return {
        "messages": [response]
    }


def route_agent(state: MessagesState):

    last_message = state["messages"][-1]

    tool_calls = getattr(
        last_message, "tool_calls", []
    )

    if not tool_calls:
        return END

    if any(
        call["name"] in WRITE_TOOLS
        for call in tool_calls
    ):
        return "approval"

    return "tools"


def route_approval(state: MessagesState):

    last_message = state["messages"][-1]

    if isinstance(last_message, ToolMessage):
        return END

    return "tools"


agent_workflow = StateGraph(MessagesState)

agent_workflow.add_node("agent", call_agent)

agent_workflow.add_node(
    "tools",
    ToolNode(
    agent_tools,
    handle_tool_errors=True
)
)

agent_workflow.add_node(
    "approval",
    approval_node
)

agent_workflow.add_edge(START, "agent")

agent_workflow.add_conditional_edges(
    "agent",
    route_agent,
    {
        "approval": "approval",
        "tools": "tools",
        END: END
    }
)

agent_workflow.add_conditional_edges(
    "approval",
    route_approval,
    {
        "tools": "tools",
        END: END
    }
)

agent_workflow.add_edge("tools", "agent")

agent_graph = agent_workflow.compile(
    checkpointer=memory
)
