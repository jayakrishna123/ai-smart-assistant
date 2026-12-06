
import os

from dotenv import load_dotenv
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings
)

load_dotenv()

embeddings = GoogleGenerativeAIEmbeddings(
    model=os.getenv(
        "GOOGLE_EMBEDDING_MODEL",
        "models/gemini-embedding-001"
    )
)
