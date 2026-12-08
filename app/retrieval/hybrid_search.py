import os

from app.database.vector_store import vector_store
from app.retrieval.keyword_search import keyword_search


def get_document_key(document):

    return (
        document.metadata["document_id"],
        document.metadata["chunk_id"]
    )


def hybrid_search(
    question: str,
    k: int = 3,
    metadata_filter: dict | None = None
):

    fetch_k = max(
        k,
        int(os.getenv("RETRIEVAL_FETCH_K", "10"))
    )

    rrf_k = int(os.getenv("RRF_K", "60"))

    semantic_results = vector_store.similarity_search(
        query=question,
        k=fetch_k,
        filter=metadata_filter
    )

    keyword_results = keyword_search(
        question=question,
        k=fetch_k,
        metadata_filter=metadata_filter
    )

    scores = {}
    documents = {}

    for results in [
        semantic_results,
        keyword_results
    ]:

        for rank, document in enumerate(
            results,
            start=1
        ):

            key = get_document_key(document)

            documents[key] = document

            scores[key] = scores.get(
                key, 0.0
            ) + 1 / (rrf_k + rank)

    ranked_keys = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    return [
        documents[key]
        for key in ranked_keys[:k]
    ]
