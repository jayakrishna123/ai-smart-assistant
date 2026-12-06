# AI Smart Assistant

A context-aware AI assistant built using FastAPI, LangChain, LangGraph, Google Gemini and PostgreSQL.

This project is part of my **AI Engineering Series**, exploring practical AI application development from intelligent workflows to production-ready agentic AI systems.

## Current Version — V2.1

### Features

- Intelligent intent classification
- Conditional workflow routing
- Specialized coding, email and general assistants
- Context-aware conversational AI
- Thread-based conversation management
- Persistent memory using PostgreSQL
- Message trimming for context optimization
- Conversation history retrieval
- Clear conversation memory
- Database connection pooling
- Interactive Swagger API documentation

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API framework |
| LangChain | LLM integration |
| LangGraph | Stateful AI orchestration |
| Google Gemini | Large language model |
| PostgreSQL | Persistent conversation storage |
| Psycopg | Database connectivity |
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
│   ├── database.py
│   └── utils.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/jayakrishna123/ai-smart-assistant.git
cd ai-smart-assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate on Windows:

```cmd
venv\Scripts\activate.bat
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Install PostgreSQL and create a database:

```sql
CREATE DATABASE ai_smart_assistant;
```

LangGraph initializes its checkpoint tables during application startup.

### 5. Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Configure your Google Gemini API key and PostgreSQL credentials.

### 6. Run the application

```bash
uvicorn app.main:app --reload
```

Swagger documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application status |
| POST | /chat | Send a message |
| GET | /history/{thread_id} | Retrieve conversation history |
| DELETE | /memory/{thread_id} | Clear conversation memory |

## Conversation Memory Example

First request:

```json
{
  "question": "My name is Jayakrishna.",
  "thread_id": "user-101"
}
```

Follow-up request:

```json
{
  "question": "What is my name?",
  "thread_id": "user-101"
}
```

The assistant retrieves the previous conversation and responds using the stored context.

Conversation memory persists across application restarts through PostgreSQL.

## Architecture

```mermaid
flowchart TD
    A[User Request] --> B[FastAPI]
    B --> C[LangGraph State]
    C --> D[Intent Classifier]
    D --> E[Coding Assistant]
    D --> F[Email Assistant]
    D --> G[General Assistant]
    E --> H[Google Gemini]
    F --> H
    G --> H
    H --> I[API Response]
    C <--> J[PostgreSQL Checkpointer]
```

## Version History

### V1.0 — Intelligent AI Workflow

- Intent classification
- Conditional routing
- Specialized AI nodes
- Gemini integration

### V2.0 — Conversation Memory

- LangGraph MessagesState
- In-memory checkpoints
- Thread-based conversations
- Message trimming
- History and clear-memory APIs

### V2.1 — Persistent Memory

- PostgreSQL integration
- PostgresSaver
- Database connection pooling
- FastAPI lifecycle management
- Conversation persistence across server restarts

## AI Engineering Series Roadmap

| Part | Topic | Status |
|---|---|---|
| 1 | Building an Intelligent AI Workflow | Completed |
| 2 | Adding Conversation Memory | Completed |
| 3 | Building a RAG Document Assistant | Upcoming |
| 4 | Vector Databases and Semantic Search | Upcoming |
| 5 | Building Tool-Calling AI Agents | Upcoming |
| 6 | Connecting AI Agents with MCP | Upcoming |
| 7 | Building Multi-Agent Systems | Upcoming |
| 8 | Self-Correcting AI Workflows | Upcoming |
| 9 | Building a Full-Stack AI Application | Upcoming |
| 10 | AI Observability and Production Readiness | Upcoming |

## Current Limitations

- Authentication and authorization are not implemented.
- Message trimming limits the number of messages sent to the model, not actual token count.
- Stored conversation history continues to grow until deleted.
- This application is intended for local development and learning.

## Author

**Jayakrishna Chadalawada**

Full-Stack Developer | Lead Engineer | Generative AI Enthusiast

- Portfolio: https://jayakrishna.in
- GitHub: https://github.com/jayakrishna123

Building intelligent applications, one hands-on session at a time.