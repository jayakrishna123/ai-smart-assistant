
from typing import Literal

from pydantic import BaseModel
from langchain_core.messages import SystemMessage, AIMessage
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder
)
from app.utils.utils import get_recent_messages

from app.llm.llm import llm, fallback_llm
from app.states.state import AgentState
from app.services.rag import generate_rag_answer
from app.retrieval.query_rewriter import rewrite_question
from app.utils.llm_resilience import (
    invoke_resilient_sync
)
from langchain_core.messages import (
    SystemMessage,
    AIMessage,
    HumanMessage
)
class IntentResult(BaseModel):

    intent: Literal[
        "coding",
        "email",
        "general",
        "rag"
    ]

# Intent classification with conversation context
def classify_intent(state: AgentState):

    prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        Classify the latest user request using
        the conversation history.

        Available intents:

        coding:
        Programming and technical coding questions.

        email:
        Writing or improving emails.

        rag:
        Questions about uploaded documents,
        company policies, employee leave,
        enterprise rules, benefits, security,
        reimbursements and related follow-ups.

        general:
        All other general questions.

        Return only the appropriate intent.
        """
    ),
    MessagesPlaceholder(variable_name="messages")
    ])
    chain = prompt | llm.with_structured_output(IntentResult)

    response = chain.invoke({
    "messages": get_recent_messages(
        state["messages"]
    )
})

    return {"intent": response.intent}


# Reusable response generation
def generate_answer(state: AgentState, instruction: str):

    recent_messages = get_recent_messages(
        state["messages"]
    )

    messages = [
        SystemMessage(content=instruction),
        *recent_messages
    ]

    response, fallback_used = invoke_resilient_sync(
        primary_model=llm,
        messages=messages,
        fallback_model=fallback_llm
    )

    return {
        "answer": response.text,
        "sources": [],
        "messages": [
            AIMessage(content=response.text)
        ],
        "fallback_used": (
            state.get("fallback_used", False)
            or fallback_used
        )
    }

# Coding assistant
def coding_node(state: AgentState):

    return generate_answer(
        state,
        "You are a senior software engineer. "
        "Explain concepts with simple code examples. "
        "Use previous conversation context."
    )


# Email assistant
def email_node(state: AgentState):

    return generate_answer(
        state,
        "You are a professional email writer. "
        "Generate a subject and concise email body. "
        "Use previous conversation context."
    )


# General assistant
def general_node(state: AgentState):

    return generate_answer(
        state,
        "You are a helpful AI assistant. "
        "Provide clear and accurate answers. "
        "Remember relevant conversation details."
    )

def rag_node(state: AgentState):

    messages = state.get("messages", [])

    human_messages = [
        message
        for message in messages
        if isinstance(message, HumanMessage)
    ]

    if len(human_messages) <= 1:

        search_question = state["question"]

    else:

        search_question = rewrite_question(
            messages
        )

    result = generate_rag_answer(
        search_question
    )

    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "search_question": search_question,
        "retrieved_context": result.get(
            "retrieved_context", ""
        ),
        "messages": [
            AIMessage(content=result["answer"])
        ],
        "fallback_used": (
            state.get("fallback_used", False)
            or result.get("fallback_used", False)
        ),
    }