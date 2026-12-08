# Part 7 — Building Multi-Agent Systems

## Architecture

The AI Smart Assistant uses a supervisor-based
multi-agent architecture built with LangGraph.

## Specialized Agents

### Supervisor Agent
- Intelligent intent classification
- Context-aware routing
- Structured output using Gemini

### General Agent
- General questions
- Coding assistance
- Email generation

### RAG Agent
- Document retrieval
- Query rewriting
- Semantic and BM25 search
- Citation-based answers

### Enterprise Agent
- MCP tool integration
- Employee information
- Leave balance
- Support ticket management
- Human approval

## Shared Infrastructure

- PostgreSQL conversation memory
- Unified FastAPI endpoints
- LangGraph checkpointing
- ChromaDB vector search
- Gemini LLM and embeddings
- Centralized API error handling

## Safety Controls

- Human approval for write operations
- Explicit tool allowlisting
- Rejection handling
- Pending workflow protection
- Current-turn tool tracking

## Future Improvements

### Part 8
- Self-correcting workflows
- Controlled retries
- Model fallback
- Failed workflow recovery
- Approval expiration
- Precondition revalidation
- Re-approval for changed requests

### Part 10
- Distributed concurrency controls
- Stronger duplicate-ticket protection
- Authentication and authorization
- Token usage monitoring
- Production observability
