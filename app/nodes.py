
from typing import Literal

from pydantic import BaseModel
from langchain_core.messages import SystemMessage, AIMessage
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder
)
from app.utils import get_recent_messages

from app.llm import llm
from app.state import AgentState


class IntentResult(BaseModel):
    intent: Literal["coding", "email", "general"]


# Intent classification with conversation context
def classify_intent(state: AgentState):

    prompt = ChatPromptTemplate.from_messages([
        ("system", """
        Classify the latest user request using
        the conversation history.

        coding: Programming-related questions.
        email: Email writing requests.
        general: All other questions.

        Consider previous messages when the user
        asks a follow-up question.
        """),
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

    response = llm.invoke(messages)

    return {
        "answer": response.text,
        "messages": [
            AIMessage(content=response.text)
        ]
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
