
import os

from dotenv import load_dotenv
from langchain_chroma import Chroma

from app.llm.embeddings import embeddings

load_dotenv()

vector_store = Chroma(
    collection_name=os.getenv(
        "CHROMA_COLLECTION",
        "enterprise_documents"
    ),
    embedding_function=embeddings,
    persist_directory=os.getenv(
        "CHROMA_DB_PATH",
        "./chroma_db"
    )
)
