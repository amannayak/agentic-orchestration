# Agentic Orchestration

> **Multi-Agent E-commerce Customer Service System**

A production-ready agentic orchestration system that uses specialized AI agents to handle e-commerce customer service queries. Built with FastAPI, OpenAI, and RAG (Retrieval Augmented Generation).

## 🎯 Overview

This system demonstrates a **hierarchical multi-agent architecture** where an orchestrator agent intelligently routes customer queries to specialized agents:

- 🎯 **OrchestrationAgent**: Classifies intent and routes to specialists
- 📦 **TrackingAgent**: Handles order status and tracking queries
- ❌ **CancellationAgent**: Processes order cancellation requests
- 💡 **ProductInfoAgent**: Answers product questions using RAG

## 🏗️ Architecture

### System Flow

```mermaid
sequenceDiagram
    participant User
    participant API as FastAPI<br/>:8081
    participant Orch as Orchestrator<br/>Agent
    participant LLM as LLM API<br/>(OpenAI/Gemini/Claude)
    participant Track as Tracking<br/>Agent
    participant Cancel as Cancellation<br/>Agent
    participant Product as Product Info<br/>Agent
    participant RAG as RAG<br/>Service
    participant Qdrant as Qdrant<br/>Vector DB
    participant Mock as Mock<br/>Backend

    User->>API: POST /chat {message}
    API->>Orch: Route message
    
    Note over Orch,LLM: Intent Classification
    Orch->>LLM: Classify intent
    LLM-->>Orch: Intent + entities
    
    alt Order Tracking
        Orch->>Track: Route to TrackingAgent
        Track->>Mock: GET /orders/{id}
        Mock-->>Track: Order data
        Track-->>Orch: Formatted response
    else Order Cancellation
        Orch->>Cancel: Route to CancellationAgent
        Cancel->>Mock: GET /orders/{id}
        Mock-->>Cancel: Order data
        Cancel->>Mock: POST /orders/{id}/cancel
        Mock-->>Cancel: Cancellation result
        Cancel-->>Orch: Formatted response
    else Product Inquiry
        Orch->>Product: Route to ProductInfoAgent
        Product->>RAG: Search query
        RAG->>LLM: Generate embeddings
        LLM-->>RAG: Vector embeddings
        RAG->>Qdrant: Semantic search
        Qdrant-->>RAG: Retrieved docs
        RAG-->>Product: Reranked results
        Product->>LLM: Generate answer
        LLM-->>Product: Final response
        Product-->>Orch: Formatted response
    end
    
    Orch-->>API: AgentResponse
    API-->>User: JSON response
```

### Component Architecture

```mermaid
graph TB
    subgraph "External Services"
        LLM[🤖 LLM API<br/>OpenAI/Gemini/Claude<br/>Compatible]
        MockAPI[🎭 Mock Backend<br/>Orders & Products]
    end

    subgraph "Client"
        User[👤 User]
        Browser[🌐 Browser<br/>Swagger UI]
    end

    subgraph "API Gateway"
        FastAPI[⚡ FastAPI Server<br/>Port 8081]
    end

    subgraph "Agent Layer"
        Orch[🎯 Orchestrator<br/>Intent Routing]
        Track[📦 Tracking<br/>Order Status]
        Cancel[❌ Cancellation<br/>Order Cancel]
        Product[💡 Product Info<br/>RAG-based Q&A]
    end

    subgraph "Service Layer"
        LLMService[📡 LLM Service<br/>API Client]
        RAGService[🔍 RAG Service<br/>Search + Rerank]
        StateService[💾 State Manager<br/>Session History]
    end

    subgraph "Data Layer"
        Qdrant[📊 Qdrant<br/>Vector Database]
    end

    User -->|HTTP Request| FastAPI
    Browser -->|Interactive Docs| FastAPI
    FastAPI --> Orch
    
    Orch -->|Route| Track
    Orch -->|Route| Cancel
    Orch -->|Route| Product
    
    Orch <-->|Classify Intent| LLMService
    Track <-->|Fetch Order| MockAPI
    Cancel <-->|Cancel Order| MockAPI
    Product -->|Search Docs| RAGService
    
    RAGService <-->|Embeddings| LLMService
    RAGService <-->|Vector Search| Qdrant
    Product <-->|Generate Answer| LLMService
    
    LLMService <-->|API Calls| LLM
    
    Orch --> StateService
    Track --> StateService
    Cancel --> StateService
    Product --> StateService

    style Orch fill:#4A90E2
    style Track fill:#50C878
    style Cancel fill:#FF6B6B
    style Product fill:#FFD700
    style LLMService fill:#9B59B6
    style RAGService fill:#3498DB
    style LLM fill:#E74C3C
```

## ✨ Features

- **Intent Classification**: Automatic routing based on user query
- **Multi-Turn Conversations**: Session-based conversation history
- **RAG-Powered Responses**: Semantic search over product documentation
- **Order Management**: Track and cancel orders via mock backend
- **Health Checks**: Built-in monitoring and status endpoints
- **Docker Ready**: Full containerization with docker-compose
- **API Documentation**: Auto-generated Swagger UI

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key

### 1. Clone and Configure

```bash
git clone <repository-url>
cd agentic-orchestration

# Copy and configure environment variables
cp .env.example .env
# Edit .env and add your OpenAI API key
```

### 2. Start Services

```bash
# One-command startup
./start.sh
```

This will:
1. ✅ Start Qdrant vector database
2. ✅ Build and start mock backend (port 8089)
3. ✅ Build and start agent service (port 8081)
4. ✅ Run health checks

### 3. Test the API

**Option 1: Swagger UI** (Interactive)

Open http://localhost:8081/docs in your browser and try the `/chat` endpoint with the examples below.

**Option 2: curl**

```bash
# Order tracking
curl -X POST http://localhost:8081/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "session_id": "ses-001",
    "message": "What is the status of order ORD-0001?"
  }'

# Product inquiry
curl -X POST http://localhost:8081/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "session_id": "ses-002",
    "message": "Which headphones do you have?"
  }'

# Order cancellation
curl -X POST http://localhost:8081/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "session_id": "ses-003",
    "message": "Cancel order ORD-0003"
  }'
```

### 4. Stop Services

```bash
./stop.sh

# To also remove data volumes
./stop.sh --volumes
```

## 📊 API Reference

### Chat Endpoint

**POST** `/chat`

| Field | Type | Description |
|-------|------|-------------|
| `session_id` | string | Unique session ID for conversation continuity |
| `message` | string | User's query or message |

**Response:**

```json
{
  "response": "Agent's response text",
  "agent": "AgentName",
  "handover": "OrchestrationAgent → SpecialistAgent",
  "tool_calls": [
    {
      "tool": "ToolName",
      "input": {...},
      "result": {...}
    }
  ]
}
```

### Interactive API Documentation

FastAPI provides **auto-generated** interactive API documentation:

- **Swagger UI**: http://localhost:8081/docs (Try endpoints in your browser)
- **ReDoc**: http://localhost:8081/redoc (Clean reading format)
- **OpenAPI JSON**: http://localhost:8081/openapi.json (Raw specification)

## 🛠️ Development

### Local Setup (without Docker)

```bash
# Install dependencies
uv sync --group llm --group rag

# Start Qdrant
docker-compose up -d qdrant

# Start mock backend (terminal 1)
uvicorn mock_backend.dummy_app:app --port 8089

# Start agent service (terminal 2)
uvicorn agentic_orchestration.app:app --port 8081 --reload
```

### Running with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# View logs
docker-compose logs -f agent-service

# Stop all services
docker-compose down
```

### RAG Data Ingestion

To ingest product knowledge into Qdrant:

```bash
# Set in .env
RAG_RUN_INGESTION=true

# Or run manually
python -c "
import asyncio
from agentic_orchestration.services.rag import run_ingestion
asyncio.run(run_ingestion())
"
```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_MODEL` | LLM model name | `gpt-4o-mini` |
| `LLM_ENDPOINT` | LLM API endpoint (OpenAI-compatible) | `https://api.openai.com/v1/` |
| `LLM_API_KEY` | LLM API key | **Required** |
| `LLM_EMBEDDING_MODEL` | Embedding model for RAG | `text-embedding-3-small` |
| `DATA_API_URL` | Mock backend URL | `http://localhost:8089` |
| `RAG_VECTOR_DB_URL` | Qdrant URL | `http://localhost:6333/` |
| `RAG_RUN_INGESTION` | Auto-ingest on startup | `false` |
| `RAG_NUM_RETRIEVAL` | Number of docs to retrieve | `5` |

See [.env.example](.env.example) for complete reference.

## 📁 Project Structure

```
agentic-orchestration/
├── agentic_orchestration/       # Main application
│   ├── agents/                  # Agent implementations
│   │   ├── base.py             # BaseAgent with shared utilities
│   │   ├── orchestration.py   # Intent classification & routing
│   │   ├── tracking_order.py  # Order tracking
│   │   ├── cancel_order.py    # Order cancellation
│   │   └── product_info.py    # Product Q&A with RAG
│   ├── services/               # Core services
│   │   ├── llm.py             # OpenAI integration
│   │   ├── rag.py             # RAG service (search + rerank)
│   │   ├── state_manager.py  # Conversation state
│   │   ├── data_model.py      # Pydantic models
│   │   └── prompts.yaml       # LLM prompts
│   ├── utils/                  # Utilities
│   │   ├── config.py          # Configuration
│   │   └── api_client.py      # Mock API client
│   ├── rag_data/              # Product knowledge base
│   └── app.py                  # FastAPI application
├── mock_backend/               # Mock e-commerce API
│   ├── dummy_app.py           # FastAPI mock server
│   └── mock_data/             # Sample orders & products
├── agent.Dockerfile            # Agent service Docker image
├── mockBackend.Dockerfile     # Mock backend Docker image
├── docker-compose.yaml         # Multi-service orchestration
├── start.sh                    # Startup script
└── stop.sh                     # Shutdown script
```

## 🎭 Agent Behaviors

### OrchestrationAgent
- Classifies user intent using LLM
- Routes to appropriate specialist agent
- Maintains conversation context
- Fallback to heuristic classification if LLM fails

### TrackingAgent
- Extracts order ID from message or context
- Validates order ID format (`ORD-XXXX`)
- Fetches order status from mock backend
- Formats tracking information with delivery estimates

### CancellationAgent
- Validates order exists and format
- Checks cancellation eligibility
- Processes cancellation via mock backend
- Provides refund information

### ProductInfoAgent
- Uses RAG to search product knowledge base
- Retrieves relevant documents from Qdrant
- Uses flashrank for reranking
- Generates contextual responses with LLM
- Supports multi-turn conversations

## 🔧 Troubleshooting

### Services won't start

```bash
# Check Docker is running
docker ps

# View logs
docker logs agentic-orchestration
docker logs mock-backend

# Restart services
./stop.sh && ./start.sh
```

### OpenAI API errors

- Verify `LLM_API_KEY` in `.env`
- Check API quota/billing
- Ensure no quotes around values in `.env`

### Qdrant connection issues

```bash
# Check Qdrant is running
curl http://localhost:6333/

# Restart Qdrant
docker-compose restart qdrant
```

**Built with** Python • FastAPI • LLM APIs (OpenAI-compatible) • Qdrant • Docker • uv
