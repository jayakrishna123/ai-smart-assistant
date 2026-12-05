from typing import Literal
from pydantic import BaseModel
from langchain_core.prompts import ChatPromptTemplate

from app.llm import llm
from app.state import AgentState


class IntentResult(BaseModel):
    intent: Literal["coding", "email", "general"]


def classify_intent(state: AgentState):

    prompt = ChatPromptTemplate.from_messages([
        ("system", """
        Classify the user's question into:
        coding: Programming-related questions.
        email: Email writing requests.
        general: All other questions.
        """),
        ("human", "{question}")
    ])

    chain = prompt | llm.with_structured_output(IntentResult)

    response = chain.invoke({
        "question": state["question"]
    })

    return {"intent": response.intent}


def generate_answer(state: AgentState, instruction: str):

    prompt = ChatPromptTemplate.from_messages([
        ("system", instruction),
        ("human", "{question}")
    ])

    chain = prompt | llm

    response = chain.invoke({
        "question": state["question"]
    })

    return {"answer": response.text}


def coding_node(state: AgentState):

    return generate_answer(
        state,
        "You are a senior software engineer. "
        "Explain concepts with simple code examples."
    )


def email_node(state: AgentState):

    return generate_answer(
        state,
        "You are a professional email writer. "
        "Generate a subject and concise email body."
    )


def general_node(state: AgentState):

    return generate_answer(
        state,
        "You are a helpful AI assistant. "
        "Provide clear and accurate answers."
    )