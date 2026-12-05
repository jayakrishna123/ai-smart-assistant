from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=5000
    )


class ChatResponse(BaseModel):
    question: str
    intent: str
    answer: str