
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000
    )

    thread_id: str = Field(
        min_length=1,
        max_length=100
    )


class ChatResponse(BaseModel):

    thread_id: str
    question: str
    intent: str
    answer: str
    sources: list[dict] = Field(default_factory=list)
    search_question: str | None = None