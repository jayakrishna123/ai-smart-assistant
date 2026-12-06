
import logging

from fastapi import FastAPI, HTTPException
from langchain_core.messages import HumanMessage

from app.graph import graph
from app.schemas import ChatRequest, ChatResponse
from app.graph import graph, memory
from contextlib import asynccontextmanager
from app.database import pool

import os
import tempfile

from fastapi import UploadFile, File

from app.document_service import process_pdf
from app.retriever import retrieve_documents

from app.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentSearchRequest,
    DocumentSearchResponse
)
from app.agent import agent_graph
from app.agent_utils import build_agent_response

from app.schemas import (
    AgentRequest,
    AgentApprovalRequest,
    AgentResponse
)

from langgraph.types import Command

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):

    try:
        pool.open()
        pool.wait()

        memory.setup()

        logger.info("PostgreSQL memory initialized")

        yield

    finally:
        pool.close()
        
app = FastAPI(
    title="AI Smart Assistant",
    version="5.0.0",
    lifespan=lifespan
)

@app.get("/")
def home():

    return {
        "message": "AI Smart Assistant",
        "version": "5.0.0",
        "memory": "Persistent",
        "database": "PostgreSQL",
        "vector_database": "ChromaDB",
        "rag": "Enabled",
        "conversational_rag": "Enabled",
        "hybrid_search": "Enabled",
        "tool_calling": "Enabled",
        "human_in_the_loop": "Enabled",
        "employee_management": "Database-backed lookup",
        "support_tickets": "Enabled"
    }

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:

        config = {
            "configurable": {
                "thread_id": request.thread_id
            }
        }

        result = graph.invoke(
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

        return ChatResponse(
            thread_id=request.thread_id,
            question=request.question,
            intent=result["intent"],
            answer=result["answer"],
            sources=result.get("sources", []),
            search_question=(
                result.get("search_question")
                if result["intent"] == "rag"
                else None
            )
        )

    except Exception:

        logger.exception("AI workflow failed")

        raise HTTPException(
            status_code=500,
            detail="AI workflow failed"
        )
    
@app.get("/history/{thread_id}")
def get_history(thread_id: str):

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    state = graph.get_state(config)

    messages = state.values.get("messages", [])

    history = [
        {
            "role": message.type,
            "content": message.content
        }
        for message in messages
    ]

    return {
        "thread_id": thread_id,
        "total_messages": len(history),
        "history": history
    }

@app.delete("/memory/{thread_id}")
def clear_memory(thread_id: str):

    memory.delete_thread(thread_id)

    return {
        "thread_id": thread_id,
        "message": "Conversation memory cleared",
        "status": "success"
    }


@app.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...)
):

    if not file.filename or not (
        file.filename.lower().endswith(".pdf")
    ):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    temp_path = None

    try:

        content = file.file.read(
            10 * 1024 * 1024 + 1
        )

        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Maximum file size is 10 MB"
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as temp_file:

            temp_file.write(content)

            temp_path = temp_file.name

        return process_pdf(
            temp_path,
            file.filename
        )

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Document processing failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        )

    finally:

        if temp_path and os.path.exists(
            temp_path
        ):
            os.remove(temp_path)

@app.post(
    "/documents/search",
    response_model=DocumentSearchResponse
)
def search_documents(
    request: DocumentSearchRequest
):

    try:

        documents = retrieve_documents(
            question=request.question,
            k=request.k,
            strategy=request.strategy,
            file_name=request.file_name
        )

        results = [
            {
                "rank": index + 1,
                "content": doc.page_content,
                "file_name": doc.metadata.get("source"),
                "page_number": doc.metadata.get(
                    "page_number"
                ),
                "document_id": doc.metadata.get(
                    "document_id"
                ),
                "chunk_id": doc.metadata.get(
                    "chunk_id"
                )
            }
            for index, doc in enumerate(documents)
        ]

        return DocumentSearchResponse(
            question=request.question,
            strategy=request.strategy,
            total_results=len(results),
            results=results
        )

    except Exception:

        logger.exception("Document search failed")

        raise HTTPException(
            status_code=500,
            detail="Document search failed"
        )


@app.post(
    "/agent/chat",
    response_model=AgentResponse
)
def agent_chat(request: AgentRequest):

    config = {
        "configurable": {
            "thread_id": f"agent:{request.thread_id}"
        },
        "recursion_limit": 25
    }

    try:

        snapshot = agent_graph.get_state(config)

        if snapshot.next:
            raise HTTPException(
                status_code=409,
                detail="A workflow is already pending. "
                       "Resolve the pending approval first."
            )

        result = agent_graph.invoke(
            {
                "messages": [
                    HumanMessage(
                        content=request.question
                    )
                ]
            },
            config=config
        )

        return build_agent_response(
            result,
            request.thread_id
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception("Agent execution failed")

        raise HTTPException(
            status_code=500,
            detail="Agent execution failed"
        )


@app.post(
    "/agent/approve",
    response_model=AgentResponse
)
def approve_agent_action(
    request: AgentApprovalRequest
):

    config = {
        "configurable": {
            "thread_id": f"agent:{request.thread_id}"
        },
        "recursion_limit": 25
    }

    try:

        snapshot = agent_graph.get_state(config)

        pending_approval = any(
            task.name == "approval"
            and task.interrupts
            for task in snapshot.tasks
        )

        if not pending_approval:

            raise HTTPException(
                status_code=409,
                detail="No pending approval found"
            )

        result = agent_graph.invoke(
            Command(
                resume=request.approved
            ),
            config=config
        )

        return build_agent_response(
            result,
            request.thread_id
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception("Agent approval failed")

        raise HTTPException(
            status_code=500,
            detail="Agent approval failed"
        )



@app.get("/agent/history/{thread_id}")
def get_agent_history(thread_id: str):

    config = {
        "configurable": {
            "thread_id": f"agent:{thread_id}"
        }
    }

    try:

        snapshot = agent_graph.get_state(config)

        messages = snapshot.values.get(
            "messages", []
        )

        return {
            "thread_id": thread_id,
            "total_messages": len(messages),
            "pending_approval": any(
                task.name == "approval"
                and task.interrupts
                for task in snapshot.tasks
            ),
            "history": [
                {
                    "role": message.type,
                    "content": message.content
                }
                for message in messages
            ]
        }

    except Exception:

        logger.exception(
            "Agent history retrieval failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Agent history retrieval failed"
        )

@app.delete("/agent/memory/{thread_id}")
def clear_agent_memory(thread_id: str):

    try:

        memory.delete_thread(
            f"agent:{thread_id}"
        )

        return {
            "thread_id": thread_id,
            "status": "success",
            "message": "Agent memory cleared"
        }

    except Exception:

        logger.exception(
            "Agent memory reset failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Agent memory reset failed"
        )
