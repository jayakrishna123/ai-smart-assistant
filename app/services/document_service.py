
import os
import hashlib

from langchain_community.document_loaders import (
    PyPDFLoader
)
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from app.database.vector_store import vector_store
from app.services.redis_service import (
    document_index_update
)

def process_pdf(file_path: str, file_name: str):

    with open(file_path, "rb") as file:
        document_id = hashlib.sha256(
            file.read()
        ).hexdigest()

    loader = PyPDFLoader(file_path)

    documents = loader.load()

    if not any(
        doc.page_content.strip()
        for doc in documents
    ):
        raise ValueError(
            "No readable text found in PDF"
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=int(
            os.getenv("CHUNK_SIZE", "1000")
        ),
        chunk_overlap=int(
            os.getenv("CHUNK_OVERLAP", "200")
        )
    )

    chunks = splitter.split_documents(
        documents
    )

    ids = []

    for index, chunk in enumerate(chunks):

        chunk.metadata["source"] = file_name
        chunk.metadata["document_id"] = document_id
        chunk.metadata["chunk_id"] = index

        chunk.metadata["page_number"] = (
            chunk.metadata.get("page", 0) + 1
        )

        ids.append(
            f"{document_id}-{index}"
        )

    with document_index_update():

        vector_store.add_documents(
            documents=chunks,
            ids=ids
        )

    return {
        "document_id": document_id,
        "file_name": file_name,
        "total_pages": len(documents),
        "total_chunks": len(chunks),
        "status": "success"
    }
