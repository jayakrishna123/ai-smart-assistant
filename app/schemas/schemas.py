from typing import Literal
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    thread_id: str = Field(
        min_length=1,
        max_length=100
    )

    question: str = Field(
        min_length=1,
        max_length=5000
    )


class ChatResponse(BaseModel):

    thread_id: str
    question: str
    intent: str
    answer: str

    sources: list[dict] = Field(
        default_factory=list
    )

    search_question: str | None = None


class DocumentSearchRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000
    )

    strategy: Literal[
        "semantic",
        "keyword",
        "mmr",
        "hybrid"
    ] = "hybrid"

    k: int = Field(
        default=3,
        ge=1,
        le=20
    )

    file_name: str | None = None


class DocumentSearchResponse(BaseModel):

    question: str
    strategy: str
    total_results: int
    results: list[dict]


class AgentRequest(BaseModel):

    thread_id: str = Field(
        min_length=1,
        max_length=100
    )

    question: str = Field(
        min_length=1,
        max_length=5000
    )


class AgentApprovalRequest(BaseModel):

    thread_id: str = Field(
        min_length=1,
        max_length=100
    )

    approved: bool


class AgentResponse(BaseModel):

    thread_id: str
    status: str
    answer: str | None = None
    approval: dict | None = None
    tools_used: list[str] = Field(
        default_factory=list
    )
class TicketResult(BaseModel):

    ticket_id: int
    employee_id: str
    subject: str
    priority: str

class MultiAgentResponse(BaseModel):

    thread_id: str

    question: str

    intent: str

    agent: str

    status: Literal[
        "completed",
        "approval_required",
        "rejected"
    ]

    answer: str | None = None

    approval: dict | None = None

    sources: list[dict] = Field(
        default_factory=list
    )

    tools_used: list[str] = Field(
        default_factory=list
    )

    search_question: str | None = None
    validation_passed: bool | None = None

    validation_feedback: str = ""

    correction_attempts: int = 0

    fallback_used: bool = False
    tickets_created: list[TicketResult] = Field(
        default_factory=list
    )
class LoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=255
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


class AuthUser(BaseModel):

    employee_id: str
    name: str

    department: str | None = None

    designation: str | None = None

    email: str
    role: str


class LoginResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    expires_in: int

    user: AuthUser