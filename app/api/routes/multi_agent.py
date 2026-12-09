import asyncio
import logging

from fastapi import APIRouter, Request, HTTPException

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from app.schemas.schemas import (
    ChatRequest,
    AgentApprovalRequest,
    MultiAgentResponse
)

from app.utils.multi_agent_utils import (
    multi_agent_config
)

from app.utils.agent_utils import build_agent_response
from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver
)

from app.database.database import async_pool

from app.utils.multi_agent_utils import (
    conversation_messages
)

from app.utils.error_handler import (
    handle_workflow_error
)

from app.utils.multi_agent_utils import (
    current_turn_messages
)

router = APIRouter(
    tags=["Multi-Agent System"]
)

logger = logging.getLogger(__name__)

locks = [asyncio.Lock() for _ in range(64)]


def thread_lock(thread_id):
    return locks[hash(thread_id) % len(locks)]


def has_pending_approval(snapshot):

    return any(
        task.name == "approval"
        and task.interrupts
        for task in snapshot.tasks
    )

def build_multi_agent_response(result, thread_id):

    current_result = {
        **result,
        "messages": current_turn_messages(
            result.get("messages", [])
        )
    }

    response = build_agent_response(
        current_result,
        thread_id
    )

    if response["status"] != "approval_required":

        response["status"] = result.get(
            "status",
            response["status"]
        )

        response["answer"] = (
            result.get("answer")
            or response["answer"]
        )

    return {
        **response,
        "question": result.get("question", ""),
        "intent": result.get("intent", ""),
        "agent": result.get("agent", ""),
        "sources": result.get("sources", []),
        "search_question": (
            result.get("search_question") or None
        ),

        # Part 8 - Validation Metadata
        "validation_passed": result.get(
            "validation_passed"
        ),
        "validation_feedback": result.get(
            "validation_feedback", ""
        ),
        "correction_attempts": result.get(
            "correction_attempts", 0
        ),
        "fallback_used": result.get(
            "fallback_used", False
        )
    }

# Unified Chat Endpoint

@router.post(
    "/chat",
    response_model=MultiAgentResponse
)
async def multi_agent_chat(
    request: ChatRequest,
    http_request: Request
):

    graph = http_request.app.state.multi_agent_graph

    config = multi_agent_config(
        request.thread_id
    )

    try:

        async with thread_lock(request.thread_id):

            snapshot = await graph.aget_state(config)

            if snapshot.next:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "A workflow is already pending. "
                        "Resolve it before continuing."
                    )
                )

            result = await graph.ainvoke(
                {
                    "question": request.question,
                    "messages": [
                        HumanMessage(
                            content=request.question
                        )
                    ]
                },
                config=config
            )

            return build_multi_agent_response(
                result,
                request.thread_id
            )

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Multi-agent approval failed")

        raise handle_workflow_error(error) from error


# Human Approval Endpoint

@router.post(
    "/chat/approve",
    response_model=MultiAgentResponse
)
async def approve_multi_agent_action(
    request: AgentApprovalRequest,
    http_request: Request
):

    graph = http_request.app.state.multi_agent_graph

    config = multi_agent_config(
        request.thread_id
    )

    try:

        async with thread_lock(request.thread_id):

            snapshot = await graph.aget_state(config)

            if not has_pending_approval(snapshot):

                raise HTTPException(
                    status_code=409,
                    detail="No pending approval found"
                )

            result = await graph.ainvoke(
                Command(
                    resume=request.approved
                ),
                config=config
            )

            return build_multi_agent_response(
                result,
                request.thread_id
            )

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Multi-agent approval failed")

        raise handle_workflow_error(error) from error

@router.get("/history/{thread_id}")
async def multi_agent_history(
    thread_id: str,
    http_request: Request
):

    graph = http_request.app.state.multi_agent_graph

    config = multi_agent_config(thread_id)

    try:

        async with thread_lock(thread_id):

            snapshot = await graph.aget_state(config)

            messages = conversation_messages(
                snapshot.values.get("messages", [])
            )

            history = [
                {
                    "role": message.type,
                    "content": message.content
                }
                for message in messages
            ]

            return {
                "thread_id": thread_id,
                "agent": snapshot.values.get("agent"),
                "total_messages": len(history),
                "pending_approval": (
                    has_pending_approval(snapshot)
                ),
                "history": history
            }

    except Exception:

        logger.exception("History retrieval failed")

        raise HTTPException(
            status_code=500,
            detail="History retrieval failed"
        )

@router.delete("/memory/{thread_id}")
async def clear_multi_agent_memory(
    thread_id: str,
    http_request: Request
):

    graph = http_request.app.state.multi_agent_graph

    config = multi_agent_config(thread_id)

    try:

        async with thread_lock(thread_id):

            snapshot = await graph.aget_state(config)

            if has_pending_approval(snapshot):

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Resolve the pending approval "
                        "before deleting memory"
                    )
                )

            memory = AsyncPostgresSaver(async_pool)

            await memory.adelete_thread(
                config["configurable"]["thread_id"]
            )

            return {
                "thread_id": thread_id,
                "status": "success",
                "message": (
                    "Multi-agent conversation memory cleared"
                )
            }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Memory deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Memory deletion failed"
        )

