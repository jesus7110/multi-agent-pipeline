# Multi-Agent RAG System

A sophisticated multi-agent conversational AI system that intelligently routes user queries to specialized agents (RAG, SQL, Web Search, Reasoning, Synthesizer) to provide comprehensive, accurate answers by combining information from multiple sources.

## Features

- **Intelligent Query Routing**: Supervisor analyzes queries and routes to appropriate agents
- **Multi-Source Information**: Combines internal documents, databases, web search, and LLM reasoning
- **Contextual Conversations**: Maintains conversation history across turns
- **Flexible Execution**: Parallel or sequential agent execution based on dependencies
- **Citation & Transparency**: Provides sources for all information
- **REST API**: FastAPI-based API for easy integration

## Architecture

### Agents

1. **RAG Agent**: Retrieves relevant documents from vector database (pgvector)
2. **SQL Agent**: Converts natural language to SQL and queries PostgreSQL
3. **Web Search Agent**: Searches the web using Tavily API
4. **Reasoning Agent**: Pure LLM reasoning and analysis
5. **Synthesizer Agent**: Combines results from multiple agents with citations

### Technology Stack

- **Orchestration**: LangGraph
- **LLMs**: Google Gemini (gemini-2.0-flash-exp)
- **Embeddings**: Google Gemini (text-embedding-004)
- **Vector DB**: PostgreSQL + pgvector
- **Database**: PostgreSQL
- **Search API**: Tavily AI
- **Language**: Python 3.11+
- **API Framework**: FastAPI

## Installation

### Prerequisites

- Python 3.11 or higher
- PostgreSQL with pgvector extension
- Google Gemini API key
- Tavily API key

### Setup

1. **Clone the repository**

```bash
cd /Users/jesus/Development/ai-agentss/multi-agent-pipeline
```

1. **Create virtual environment**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

1. **Install dependencies**

```bash
pip install -r requirements.txt
```

1. **Set up PostgreSQL with pgvector**

```bash
# Install PostgreSQL (if not already installed)
# On macOS:
brew install postgresql@15

# Start PostgreSQL
brew services start postgresql@15

# Create database
createdb multi_agent_db

# Install pgvector extension
psql multi_agent_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

1. **Create database tables**

```sql
-- Connect to database
psql multi_agent_db

-- Create documents table for vector store
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    metadata JSONB,
    embedding vector(1536),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for vector similarity search
CREATE INDEX ON documents USING ivfflat (embedding vector_cosine_ops);

-- Example: Create a sales table for SQL agent
CREATE TABLE IF NOT EXISTS sales (
    id SERIAL PRIMARY KEY,
    quarter INTEGER,
    year INTEGER,
    revenue DECIMAL(12, 2),
    region VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

1. **Configure environment variables**

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your API keys and database URL
# Required:
# - OPENAI_API_KEY
# - TAVILY_API_KEY
# - POSTGRES_URL
```

Example `.env`:

```env
GEMINI_API_KEY=your-gemini-api-key
TAVILY_API_KEY=tvly-...
POSTGRES_URL=postgresql://user:password@localhost:5432/multi_agent_db

LLM_MODEL=gemini-2.0-flash-exp
EMBEDDING_MODEL=models/text-embedding-004
LOG_LEVEL=INFO
```

## Usage

### Starting the Server

```bash
# Development mode (with auto-reload)
python -m src.main

# Or using uvicorn directly
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### API Documentation

Interactive API documentation is available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Example API Requests

#### Query Endpoint

```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What were our Q4 sales compared to industry average?",
    "session_id": "user_123"
  }'
```

Response:

```json
{
  "answer": "Our Q4 2024 sales reached $4.2M [1], which exceeds the industry average of $3.5M [2] by 20%...",
  "sources": [
    {
      "type": "database",
      "source": "Internal Database",
      "query": "SELECT SUM(revenue)..."
    },
    {
      "type": "web",
      "source": "Industry Report 2025",
      "url": "https://..."
    }
  ],
  "agents_used": ["sql", "web_search", "synthesizer"],
  "metadata": {
    "session_id": "user_123",
    "timestamp": "2025-02-10T10:30:45Z",
    "turn_count": 1
  }
}
```

#### Get Session

```bash
curl "http://localhost:8000/api/v1/session/user_123"
```

#### Health Check

```bash
curl "http://localhost:8000/health"
```

### Python Client Example

```python
import requests

# Query the system
response = requests.post(
    "http://localhost:8000/api/v1/query",
    json={
        "question": "What's our vacation policy for contractors?",
        "session_id": "demo_session"
    }
)

result = response.json()
print(f"Answer: {result['answer']}")
print(f"Agents used: {result['agents_used']}")
```

## Project Structure

```
multi-agent-pipeline/
├── src/
│   ├── agents/              # Agent implementations
│   │   ├── base.py         # Base agent class
│   │   ├── retriever/      # RAG agent
│   │   ├── sql/            # SQL agent
│   │   ├── web_search/     # Web search agent
│   │   ├── reasoning/      # Reasoning agent
│   │   └── synthesizer/    # Synthesizer agent
│   ├── api/                # API clients
│   │   ├── llm_clients.py  # LLM client wrapper
│   │   ├── embedding_clients.py
│   │   └── search_clients.py
│   ├── config/             # Configuration
│   │   └── settings.py     # Pydantic settings
│   ├── orchestration/      # LangGraph workflow
│   │   ├── state.py        # State schema
│   │   ├── supervisor.py   # Supervisor logic
│   │   ├── nodes.py        # Node functions
│   │   ├── edges.py        # Edge logic
│   │   └── graph.py        # Graph definition
│   ├── storage/            # Data storage
│   │   ├── database.py     # PostgreSQL interface
│   │   └── vector_store.py # pgvector interface
│   ├── utils/              # Utilities
│   │   ├── logging.py
│   │   ├── exceptions.py
│   │   ├── validators.py
│   │   └── helpers.py
│   └── main.py             # FastAPI application
├── tests/                  # Test files
├── docs/                   # Documentation
├── requirements.txt        # Dependencies
├── .env.example           # Environment template
└── README.md              # This file
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
ruff check src/
```

### Adding Sample Data

To test the RAG agent, add some documents to the vector store:

```python
from src.storage.vector_store import VectorStore
from src.api.embedding_clients import EmbeddingClient

# Initialize clients
vector_store = VectorStore()
embedding_client = EmbeddingClient()

# Sample documents
documents = [
    {
        "content": "Our vacation policy allows 20 days per year for full-time employees...",
        "metadata": {"source": "HR Policy Manual", "section": "Benefits"}
    },
    {
        "content": "Contractors follow the same vacation policy as full-time employees...",
        "metadata": {"source": "Contractor Guidelines", "section": "Time Off"}
    }
]

# Generate embeddings
texts = [doc["content"] for doc in documents]
embeddings = embedding_client.embed_documents(texts)

# Add to vector store
vector_store.add_documents(documents, embeddings)
```

## Configuration

Key configuration options in `.env`:

- `GEMINI_API_KEY`: Google Gemini API key
- `TAVILY_API_KEY`: Tavily search API key
- `POSTGRES_URL`: PostgreSQL connection string
- `LLM_MODEL`: LLM model to use (default: gemini-2.0-flash-exp)
- `EMBEDDING_MODEL`: Embedding model (default: models/text-embedding-004)
- `RAG_TOP_K`: Number of documents to retrieve (default: 5)
- `RAG_SIMILARITY_THRESHOLD`: Minimum similarity score (default: 0.7)
- `SQL_QUERY_TIMEOUT`: SQL query timeout in seconds (default: 30)
- `WEB_SEARCH_MAX_RESULTS`: Max web search results (default: 5)

## Troubleshooting

### Common Issues

1. **PostgreSQL connection error**
   - Ensure PostgreSQL is running: `brew services list`
   - Check connection string in `.env`

2. **pgvector extension not found**
   - Install pgvector: `brew install pgvector`
   - Enable in database: `CREATE EXTENSION vector;`

3. **API key errors**
   - Verify API keys in `.env`
   - Check key permissions and quotas

4. **Import errors**
   - Ensure virtual environment is activated
   - Reinstall dependencies: `pip install -r requirements.txt`

## License

MIT License

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## Support

For questions or issues, please open a GitHub issue.
