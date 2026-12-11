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
from app.utils.agent_utils import (
    build_agent_response,
    extract_created_tickets
)
from app.utils.multi_agent_utils import (
    multi_agent_config
)
import json

from fastapi.responses import StreamingResponse

from app.utils.agent_utils import build_agent_response
from langgraph.checkpoint.postgres.aio import (
    AsyncPostgresSaver
)
from app.utils.observability import (
    WORKFLOW_RECOVERY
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
from app.utils.observability import STREAM_ERRORS

from app.config.workflow_config import (
    workflow_config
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
        ),
        "tickets_created": extract_created_tickets(
            current_result["messages"]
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

# Public workflow progress labels

WORKFLOW_PROGRESS = {
    "supervisor": "Request classified",
    "general_agent": "Answer generated",
    "rag_agent": "Documents retrieved and answer generated",
    "enterprise_agent": "Enterprise request processed",
    "tools": "Tool results received",
    "response_validator": "Response validation completed",
    "self_correction": "Answer correction completed",
    "approval_preparation": "Approval request prepared",
    "validation_failed": "Unable to validate answer",
    "finalize_response": "Final response prepared"
}


def stream_event(event_type, **data):

    if (
        event_type == "error"
        and workflow_config.METRICS_ENABLED
    ):

        STREAM_ERRORS.inc()

    return json.dumps({
        "type": event_type,
        **data
    }) + "\n"

@router.post("/chat/stream")
async def stream_multi_agent_chat(
    request: ChatRequest,
    http_request: Request
):

    graph = http_request.app.state.multi_agent_graph

    config = multi_agent_config(
        request.thread_id
    )

    async def generate_events():

        try:

            async with thread_lock(request.thread_id):

                snapshot = await graph.aget_state(config)

                if snapshot.next:

                    raise HTTPException(
                        status_code=409,
                        detail="A workflow is already pending."
                    )

                yield stream_event(
                    "progress",
                    message="Analyzing your request..."
                )

                async for update in graph.astream(
                    {
                        "question": request.question,
                        "messages": [
                            HumanMessage(
                                content=request.question
                            )
                        ]
                    },
                    config=config,
                    stream_mode="updates"
                ):

                    for node_name in update:

                        label = WORKFLOW_PROGRESS.get(
                            node_name
                        )

                        if label:

                            yield stream_event(
                                "progress",
                                message=label
                            )

                # Read the final persisted state

                snapshot = await graph.aget_state(config)

                result = dict(snapshot.values or {})

                if has_pending_approval(snapshot):

                    result["__interrupt__"] = [
                        item
                        for task in snapshot.tasks
                        if task.name == "approval"
                        for item in task.interrupts
                    ]

                elif snapshot.next:

                    raise HTTPException(
                        status_code=409,
                        detail="Workflow requires recovery."
                    )

                response = build_multi_agent_response(
                    result,
                    request.thread_id
                )

                validated_response = (
                    MultiAgentResponse.model_validate(
                        response
                    ).model_dump(mode="json")
                )

                yield stream_event(
                    "final",
                    data=validated_response
                )

        except HTTPException as error:

            yield stream_event(
                "error",
                message=str(error.detail),
                status=error.status_code
            )

        except Exception as error:

            logger.exception("Streaming workflow failed")

            http_error = handle_workflow_error(error)

            yield stream_event(
                "error",
                message=str(http_error.detail),
                status=http_error.status_code
            )

    return StreamingResponse(
        generate_events(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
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

            values = snapshot.values or {}

            messages = conversation_messages(
                values.get("messages", [])
            )

            pending_approval = has_pending_approval(
                snapshot
            )

            workflow_blocked = bool(
                snapshot.next
            ) and not pending_approval

            history = [
                {
                    "role": message.type,
                    "content": message.text
                }
                for message in messages
            ]

            latest_response = None

            if messages and not workflow_blocked:

                result = dict(values)

                if pending_approval:

                    result["__interrupt__"] = [
                        item
                        for task in snapshot.tasks
                        if task.name == "approval"
                        for item in task.interrupts
                    ]

                latest_response = build_multi_agent_response(
                    result,
                    thread_id
                )

            return {
                "thread_id": thread_id,
                "agent": values.get("agent"),
                "total_messages": len(history),
                "pending_approval": pending_approval,
                "workflow_blocked": workflow_blocked,
                "latest_response": latest_response,
                "history": history
            }

    except Exception:

        logger.exception("History retrieval failed")

        raise HTTPException(
            status_code=500,
            detail="History retrieval failed"
        )
SAFE_RECOVERY_NODES = {
    "general_agent",
    "rag_agent",
    "response_validator",
    "self_correction",
    "validation_failed",
    "finalize_response"
}


@router.post(
    "/chat/recover/{thread_id}",
    response_model=MultiAgentResponse
)
async def recover_workflow(
    thread_id: str,
    http_request: Request
):

    graph = http_request.app.state.multi_agent_graph

    config = multi_agent_config(thread_id)

    try:

        async with thread_lock(thread_id):

            snapshot = await graph.aget_state(config)

            if not snapshot.next:

                raise HTTPException(
                    status_code=409,
                    detail="No unfinished workflow found"
                )

            if any(
                task.interrupts
                for task in snapshot.tasks
            ):

                raise HTTPException(
                    status_code=409,
                    detail="Resolve pending approval first"
                )

            if (
                not set(snapshot.next).issubset(
                    SAFE_RECOVERY_NODES
                )
                or snapshot.values.get("intent")
                not in {
                    "general", "coding", "email", "rag"
                }
            ):

                raise HTTPException(
                    status_code=409,
                    detail="Manual workflow review required"
                )

            result = await graph.ainvoke(
                None,
                config=config
            )

            latest = await graph.aget_state(config)

            if latest.next:

                raise HTTPException(
                    status_code=409,
                    detail="Workflow is still incomplete"
                )

            if workflow_config.METRICS_ENABLED:

                WORKFLOW_RECOVERY.labels(
                    result="success"
                ).inc()

            return build_multi_agent_response(
                result,
                thread_id
            )

    except HTTPException:

        raise

    except Exception as error:

        if workflow_config.METRICS_ENABLED:

            WORKFLOW_RECOVERY.labels(
                result="failed"
            ).inc()

        logger.exception("Workflow recovery failed")

        raise handle_workflow_error(error) from error
    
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

