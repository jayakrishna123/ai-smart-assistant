from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder
)

from app.llm.llm import llm
from app.utils.utils import get_recent_messages


def rewrite_question(messages):

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are a search query rewriting assistant.

            Rewrite the latest user question into a
            standalone question using conversation history.

            Rules:
            1. Resolve references like it, they and them.
            2. Preserve the original meaning.
            3. Do not answer the question.
            4. Do not invent information.
            5. If the question is already standalone,
               return it unchanged.
            6. Return only the rewritten question.
            """
        ),
        MessagesPlaceholder(variable_name="messages")
    ])

    chain = prompt | llm

    response = chain.invoke({
        "messages": get_recent_messages(messages)
    })

    return response.text.strip()
