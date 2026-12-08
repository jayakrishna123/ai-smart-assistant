
from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition
)

from langchain_core.messages import SystemMessage

from app.llm.llm import llm
from app.mcp.client import get_mcp_tools

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.database.database import pool, async_pool

from langchain_core.messages import ToolMessage
from app.nodes.approval import approval_node
from app.tools.tools import create_support_ticket
from langgraph.types import Command

async def build_mcp_graph():

    # Initialize PostgreSQL memory
    mcp_memory = AsyncPostgresSaver(async_pool)

    await mcp_memory.setup()

    # Discover tools from MCP server
    mcp_tools = await get_mcp_tools()

    agent_tools = [
        *mcp_tools,
        create_support_ticket
    ]

    mcp_llm = llm.bind_tools(agent_tools)

    # Agent node
    async def call_agent(state: MessagesState):

        system_message = SystemMessage(
            content="""
            Support ticket creation requires human approval.

            Ask for missing employee ID, subject and description.

            Never claim a ticket was created unless the
            tool confirms successful creation.

            If approval is rejected, do not retry the operation.

            Always retrieve current employee information
            and leave balances using available tools."""
        )

        response = await mcp_llm.ainvoke([
            system_message,
            *state["messages"]
        ])

        return {
            "messages": [response]
        }

    def route_agent(state: MessagesState):

        last_message = state["messages"][-1]

        tool_calls = getattr(
            last_message,
            "tool_calls",
            []
        )

        if not tool_calls:
            return END

        if any(
            call["name"] == "create_support_ticket"
            for call in tool_calls
        ):
            return "approval"

        return "tools"


    def route_approval(state: MessagesState):

        last_message = state["messages"][-1]

        if isinstance(last_message, ToolMessage):
            return END

        return "tools"

    # Create LangGraph workflow
    
    workflow = StateGraph(MessagesState)

    workflow.add_node(
        "agent",
        call_agent
    )

    workflow.add_node(
        "tools",
        ToolNode(
            agent_tools,
            handle_tool_errors=True
        )
    )

    workflow.add_node(
        "approval",
        approval_node
    )

    workflow.add_edge(START, "agent")

    workflow.add_conditional_edges(
        "agent",
        route_agent,
        {
            "approval": "approval",
            "tools": "tools",
            END: END
        }
    )

    workflow.add_conditional_edges(
        "approval",
        route_approval,
        {
            "tools": "tools",
            END: END
        }
    )

    workflow.add_edge("tools", "agent")

    return workflow.compile(
        checkpointer=mcp_memory
    )




async def test_mcp_agent():

    from langchain_core.messages import HumanMessage
    from uuid import uuid4

    # Open synchronous connection pool
    pool.open()

    try:

        pool.wait()

        # Open asynchronous connection pool
        await async_pool.open()

        await async_pool.wait()

        graph = await build_mcp_graph()

        config = {
            "configurable": {
                "thread_id": f"mcp:approval-{uuid4()}"
            },
            "recursion_limit": 25
        }

        question = (
            "Create a high priority support ticket "
            "for employee EMP001. "
            "Subject: Laptop not working. "
            "Description: Laptop is not starting."
        )

        print("\nQuestion:", question)

        result = await graph.ainvoke(
            {
                "messages": [
                    HumanMessage(content=question)
                ]
            },
            config=config
        )

        while result.get("__interrupt__"):

            print("\nApproval required:")

            print(
                result["__interrupt__"][0].value
            )

            decision = input(
                "\nApprove ticket creation? (yes/no): "
            )

            approved = (
                decision.strip().lower() == "yes"
            )

            result = await graph.ainvoke(
                Command(resume=approved),
                config=config
            )

            if not approved:

                print("\nTicket creation rejected.")

                return

        print(
            "\nFinal Answer:",
            result["messages"][-1].text
        )

    finally:

        await async_pool.close()

        pool.close()


if __name__ == "__main__":

    import asyncio
    import sys

    if sys.platform == "win32":

        asyncio.set_event_loop_policy(
            asyncio.WindowsSelectorEventLoopPolicy()
        )

    asyncio.run(test_mcp_agent())
