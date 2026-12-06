
from app.vector_store import vector_store


def retrieve_documents(question: str, k: int = 3):

    documents = vector_store.similarity_search(
        query=question,
        k=k
    )

    return documents
