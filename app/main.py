
import logging

from fastapi import FastAPI, HTTPException
from langchain_core.messages import HumanMessage

from app.graph import graph
from app.schemas import ChatRequest, ChatResponse
from app.graph import graph, memory
from contextlib import asynccontextmanager
from app.database import pool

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
    description="Conversational AI with PostgreSQL Memory",
    version="2.1.0",
    lifespan=lifespan
)

@app.get("/")
def home():

    return {
        "message": "AI Smart Assistant is running",
        "version": "2.1.0",
        "memory": "persistent",
        "database": "PostgreSQL"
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
            answer=result["answer"]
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