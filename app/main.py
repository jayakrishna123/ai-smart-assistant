import logging

from fastapi import FastAPI, HTTPException
from app.graph import graph
from app.schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Smart Assistant",
    description="FastAPI + LangChain + LangGraph + Gemini",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "AI Smart Assistant is running",
        "status": "success"
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        result = graph.invoke({
            "question": request.question,
            "intent": "",
            "answer": ""
        })

        return ChatResponse(
            question=result["question"],
            intent=result["intent"],
            answer=result["answer"]
        )

    except Exception:
        logger.exception("AI workflow failed")

        raise HTTPException(
            status_code=500,
            detail="AI workflow failed"
        )