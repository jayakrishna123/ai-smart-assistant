import os

from app.database.vector_store import vector_store
from app.retrieval.keyword_search import keyword_search
from app.retrieval.hybrid_search import hybrid_search

from time import perf_counter

from langchain_core.documents import Document

from app.config.workflow_config import workflow_config

from app.services.redis_service import (
    build_cache_key,
    get_cache,
    set_cache,
    get_document_cache_version
)

from app.utils.observability import (
    RETRIEVAL_DURATION
)

def _retrieve_documents(
    question: str,
    k: int | None = None,
    strategy: str | None = None,
    file_name: str | None = None
):

    k = k if k is not None else int(
        os.getenv("RETRIEVAL_TOP_K", "3")
    )

    strategy = strategy or os.getenv(
        "RETRIEVAL_STRATEGY",
        "hybrid"
    )

    metadata_filter = (
        {"source": file_name}
        if file_name else None
    )

    if strategy == "hybrid":

        return hybrid_search(
            question,
            k=k,
            metadata_filter=metadata_filter
        )

    if strategy == "keyword":

        return keyword_search(
            question,
            k=k,
            metadata_filter=metadata_filter
        )

    if strategy == "mmr":

        return vector_store.max_marginal_relevance_search(
            query=question,
            k=k,
            fetch_k=max(
                k,
                int(os.getenv(
                    "RETRIEVAL_FETCH_K", "10"
                ))
            ),
            lambda_mult=float(
                os.getenv("MMR_LAMBDA", "0.5")
            ),
            filter=metadata_filter
        )

    if strategy == "semantic":

        results = (
            vector_store.similarity_search_with_score(
                query=question,
                k=k,
                filter=metadata_filter
            )
        )

        threshold = os.getenv(
            "RETRIEVAL_MAX_DISTANCE", ""
        ).strip()

        return [
            doc
            for doc, distance in results
            if not threshold
            or distance <= float(threshold)
        ]

    raise ValueError(
        f"Unsupported retrieval strategy: {strategy}"
    )
def retrieve_documents(
    question: str,
    k: int | None = None,
    strategy: str | None = None,
    file_name: str | None = None
):

    start_time = perf_counter()

    k = k if k is not None else int(
        os.getenv("RETRIEVAL_TOP_K", "3")
    )

    strategy = strategy or os.getenv(
        "RETRIEVAL_STRATEGY",
        "hybrid"
    )

    metric_strategy = (
        strategy
        if strategy in {
            "hybrid", "keyword", "semantic", "mmr"
        }
        else "unsupported"
    )

    try:

        if not workflow_config.REDIS_ENABLED:

            return _retrieve_documents(
                question,
                k=k,
                strategy=strategy,
                file_name=file_name
            )

        version = get_document_cache_version()

        # Avoid caching during document ingestion

        if version is None:

            return _retrieve_documents(
                question,
                k=k,
                strategy=strategy,
                file_name=file_name
            )

        cache_key = build_cache_key(
            "retrieval",
            {
                "workspace": "shared-admin",
                "version": version,
                "question": question.strip(),
                "k": k,
                "strategy": strategy,
                "file_name": file_name,
                "fetch_k": os.getenv(
                    "RETRIEVAL_FETCH_K", "10"
                ),
                "rrf_k": os.getenv("RRF_K", "60"),
                "mmr_lambda": os.getenv(
                    "MMR_LAMBDA", "0.5"
                ),
                "max_distance": os.getenv(
                    "RETRIEVAL_MAX_DISTANCE", ""
                )
            }
        )

        cached = get_cache(
            cache_key,
            "retrieval"
        )

        if isinstance(cached, list):

            try:

                documents = [
                    Document.model_validate(item)
                    for item in cached
                ]

                return documents

            except (ValueError, TypeError):
                pass

        # Cache miss - use existing retrieval

        documents = _retrieve_documents(
            question,
            k=k,
            strategy=strategy,
            file_name=file_name
        )

        # Cache only if the document index
        # has not changed during retrieval

        if (
            documents
            and get_document_cache_version() == version
        ):

            set_cache(
                cache_key,
                [
                    document.model_dump(mode="json")
                    for document in documents
                ],
                "retrieval"
            )

        return documents

    finally:

        if workflow_config.METRICS_ENABLED:

            RETRIEVAL_DURATION.labels(
                strategy=metric_strategy
            ).observe(
                perf_counter() - start_time
            )

def search_with_scores(question: str, k: int = 3):

    results = vector_store.similarity_search_with_score(
        query=question,
        k=k
    )

    return [
        {
            "content": doc.page_content,
            "file_name": doc.metadata.get("source"),
            "page_number": doc.metadata.get("page_number"),
            "distance": float(score)
        }
        for doc, score in results
    ]


def search_by_metadata(
    question: str,
    file_name: str,
    k: int = 3
):

    return retrieve_documents(
        question,
        k=k,
        strategy="semantic",
        file_name=file_name
    )


def search_with_threshold(
    question: str,
    max_distance: float,
    k: int = 3
):

    results = vector_store.similarity_search_with_score(
        query=question,
        k=k
    )

    return [
        doc
        for doc, distance in results
        if distance <= max_distance
    ]


def search_with_mmr(question: str, k: int = 3):

    return retrieve_documents(
        question,
        k=k,
        strategy="mmr"
    )
