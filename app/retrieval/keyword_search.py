import re

from rank_bm25 import BM25Okapi
from langchain_core.documents import Document

from app.database.vector_store import vector_store


def tokenize(text: str):

    return re.findall(
        r"\b\w+\b",
        text.lower()
    )


def keyword_search(
    question: str,
    k: int = 3,
    metadata_filter: dict | None = None
):

    filters = {}

    if metadata_filter:
        filters["where"] = metadata_filter

    data = vector_store.get(
        include=["documents", "metadatas"],
        **filters
    )

    documents = [
        Document(
            page_content=content,
            metadata=metadata or {},
            id=doc_id
        )
        for doc_id, content, metadata in zip(
            data["ids"],
            data["documents"],
            data["metadatas"]
        )
        if content and tokenize(content)
    ]

    if not documents:
        return []

    tokenized_documents = [
        tokenize(doc.page_content)
        for doc in documents
    ]

    bm25 = BM25Okapi(tokenized_documents)

    query_tokens = tokenize(question)

    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)

    query_terms = set(query_tokens)

    ranked_indices = sorted(
        (
            i for i, tokens
            in enumerate(tokenized_documents)
            if query_terms.intersection(tokens)
        ),
        key=lambda i: scores[i],
        reverse=True
    )[:k]

    return [
        documents[index]
        for index in ranked_indices
    ]
