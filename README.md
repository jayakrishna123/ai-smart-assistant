# AI Smart Assistant 🤖

An intelligent AI assistant built using FastAPI, LangChain, LangGraph and Google Gemini. The application automatically identifies user intent and routes requests to specialized AI workflows.

## Features

- AI-powered intent classification
- Conditional workflow routing using LangGraph
- Programming and coding assistant
- Professional email generation
- General question answering
- REST API integration
- Interactive Swagger documentation
- Environment-based API key configuration

## Technology Stack

- Python
- FastAPI
- LangChain
- LangGraph
- Google Gemini
- Pydantic
- Uvicorn

## Architecture

User Request → FastAPI → Intent Classifier → LangGraph Conditional Routing → Specialized Node → Gemini → API Response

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
│   └── schemas.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

Create a virtual environment:

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```cmd
venv\Scripts\activate.bat
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` and configure your Google Gemini API key.

Start the application:

```bash
uvicorn app.main:app --reload
```

Open Swagger UI:

http://127.0.0.1:8000/docs

## Sample API Request

POST /chat

```json
{
  "question": "Explain Angular Signals with an example"
}
```

The application classifies the request and generates a response using the appropriate AI workflow.

## Future Enhancements

- Conversation memory
- Retrieval-Augmented Generation (RAG)
- PDF and document processing
- AI tool calling
- Multi-agent workflows
- Streaming responses
- React-based frontend
- Authentication and rate limiting
- Automated testing and CI/CD

## Author

Jayakrishna Chadalawada

Portfolio: https://jayakrishna.in