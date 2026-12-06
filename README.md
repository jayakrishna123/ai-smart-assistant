# AI Smart Assistant

An intelligent AI assistant built using FastAPI, LangChain, LangGraph, Gemini, PostgreSQL and ChromaDB.

The application supports intelligent intent routing, persistent conversation memory, document-based question answering and conversational RAG.

## Features

- Intelligent intent classification
- Coding, email and general-purpose assistance
- Persistent conversation memory using PostgreSQL
- PDF document uploading and processing
- Text chunking and Gemini embeddings
- Persistent vector storage using ChromaDB
- Semantic similarity search
- Retrieval-Augmented Generation (RAG)
- Conversational question rewriting
- Document and page references
- REST APIs with Swagger documentation

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Programming language |
| FastAPI | REST API framework |
| LangChain | LLM and embedding integration |
| LangGraph | AI workflow orchestration |
| Google Gemini | Answer generation |
| Gemini Embeddings | Text-to-vector conversion |
| PostgreSQL | Persistent conversation memory |
| ChromaDB | Vector database |
| PyPDF | PDF text extraction |
| Pydantic | Request and response validation |

## Project Structure

```text
ai-smart-assistant/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── graph.py
│   ├── nodes.py
│   ├── state.py
│   ├── llm.py
│   ├── schemas.py
│   ├── utils.py
│   ├── database.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── document_service.py
│   ├── retriever.py
│   ├── rag.py
│   └── query_rewriter.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/jayakrishna123/ai-smart-assistant.git
cd ai-smart-assistant
```

Create and activate a virtual environment on Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Configuration

Create a `.env` file using `.env.example`.

```env
GOOGLE_API_KEY=your_api_key
GOOGLE_MODEL=gemini-3.5-flash-lite
GOOGLE_EMBEDDING_MODEL=models/gemini-embedding-001

DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_smart_assistant
DB_USER=postgres
DB_PASSWORD=your_password

CHROMA_DB_PATH=./chroma_db
CHROMA_COLLECTION=enterprise_documents

CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

Create a PostgreSQL database named `ai_smart_assistant` before starting the application.

## Run the Application

```bash
uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application information |
| POST | /chat | Intelligent AI conversation |
| GET | /history/{thread_id} | Retrieve conversation history |
| DELETE | /memory/{thread_id} | Clear conversation memory |
| POST | /documents/upload | Upload and index PDF documents |

## Example RAG Request

Upload a PDF using the document upload endpoint before asking document-related questions.

```json
{
    "thread_id": "rag-101",
    "question": "How many annual leaves do employees get?"
}
```

Follow-up question using the same thread:

```json
{
    "thread_id": "rag-101",
    "question": "Can I carry them forward?"
}
```

The assistant rewrites follow-up questions using conversation history, retrieves relevant document chunks and generates grounded answers with source references.

## AI Engineering Series Roadmap

| Part | Topic | Status |
|---|---|---|
| 1 | Building an Intelligent AI Workflow | Completed |
| 2 | Adding Conversation Memory | Completed |
| 3 | Building a RAG Document Assistant | Completed |
| 4 | Vector Databases and Semantic Search | Upcoming |
| 5 | Building Tool-Calling AI Agents | Upcoming |
| 6 | Connecting AI Agents with MCP | Upcoming |
| 7 | Building Multi-Agent Systems | Upcoming |
| 8 | Self-Correcting AI Workflows | Upcoming |
| 9 | Building a Full-Stack AI Application | Upcoming |
| 10 | AI Observability and Production Readiness | Upcoming |

## Current Limitations

- PDF documents must contain extractable text.
- Documents share a single vector collection.
- Retrieval uses top-3 similarity search.
- Source references represent retrieved document pages.
- Authentication and document-level access control are not implemented.
- This project is intended for learning and local development.

## Author

Jayakrishna Chadalawada

Full-Stack Developer | AI Engineering Enthusiast

- Portfolio: https://jayakrishna.in
- GitHub: https://github.com/jayakrishna123