import os

from dotenv import load_dotenv

from langchain_google_genai import (
    ChatGoogleGenerativeAI
)

from app.config.workflow_config import (
    workflow_config
)

load_dotenv()


primary_model_name = os.getenv(
    "GOOGLE_MODEL",
    "gemini-3.5-flash-lite"
)


llm = ChatGoogleGenerativeAI(
    model=primary_model_name,
    max_retries=2
)


fallback_llm = None


if (
    workflow_config.FALLBACK_MODEL
    and workflow_config.FALLBACK_MODEL
    != primary_model_name
):

    fallback_llm = ChatGoogleGenerativeAI(
        model=workflow_config.FALLBACK_MODEL,
        max_retries=2
    )