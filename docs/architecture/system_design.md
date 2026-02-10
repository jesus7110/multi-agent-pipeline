# Multi-Agent RAG System - Complete Architecture

## Table of Contents

1. [System Overview](#system-overview)
2. [High-Level Architecture](#high-level-architecture)
3. [Complete Query Flow](#complete-query-flow)
4. [Component Details](#component-details)
5. [REST API Specifications](#rest-api-specifications)
6. [Data Flow & State Management](#data-flow--state-management)
7. [Agent Coordination](#agent-coordination)
8. [Storage Architecture](#storage-architecture)
9. [Deployment Architecture](#deployment-architecture)
10. [Sequence Diagrams](#sequence-diagrams)

---

## System Overview

### Purpose

A multi-agent conversational AI system that intelligently routes user queries to specialized agents (RAG, SQL, Web Search, Reasoning, Synthesizer) to provide comprehensive, accurate answers by combining information from multiple sources.

### Key Capabilities

- **Intelligent Routing**: Supervisor analyzes queries and routes to appropriate agents
- **Multi-Source Information**: Combines internal documents, databases, web search, and reasoning
- **Contextual Conversations**: Maintains conversation history across turns
- **Flexible Execution**: Parallel or sequential agent execution based on dependencies
- **Citation & Transparency**: Provides sources for all information

### Technology Stack

- **Orchestration**: LangGraph
- **LLMs**: OpenAI GPT-4o / Anthropic Claude
- **Embeddings**: OpenAI text-embedding-3-small
- **Vector DB**: PostgreSQL + pgvector
- **Database**: PostgreSQL
- **Search API**: Tavily AI / Brave Search
- **Language**: Python 3.11+
- **API Framework**: FastAPI

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│  (Web UI / Mobile App / API Consumers / CLI)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                       REST API Layer                             │
│  FastAPI Application (main.py)                                   │
│  - /query (POST) - Process user queries                         │
│  - /session/{id} (GET) - Get session details                    │
│  - /health (GET) - Health check                                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Orchestration Layer                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              LangGraph Workflow (graph.py)                │  │
│  │                                                            │  │
│  │  Entry Point: Supervisor Node                            │  │
│  │       │                                                    │  │
│  │       ├─→ Conditional Routing                            │  │
│  │       │                                                    │  │
│  │       ├─→ Agent Nodes (RAG/SQL/Web/Reasoning)           │  │
│  │       │                                                    │  │
│  │       ├─→ Synthesizer Node (if multiple agents)          │  │
│  │       │                                                    │  │
│  │       └─→ Output Node                                     │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  Session Manager (In-Memory Dict for Demo)                      │
│  State Manager (AgentState TypedDict)                           │
└────────────────────────────┬────────────────────────────────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
          ▼                  ▼                  ▼
┌─────────────────┐ ┌────────────────┐ ┌──────────────────┐
│  Agent Layer    │ │  API Clients   │ │  Storage Layer   │
├─────────────────┤ ├────────────────┤ ├──────────────────┤
│ • RAG Agent     │ │ • LLM Clients  │ │ • PostgreSQL     │
│ • SQL Agent     │ │   (OpenAI/     │ │   - User Data    │
│ • Web Search    │ │    Anthropic)  │ │   - SQL Tables   │
│ • Reasoning     │ │ • Embedding    │ │                  │
│ • Synthesizer   │ │   Clients      │ │ • pgvector       │
│                 │ │ • Search APIs  │ │   - Document     │
│                 │ │   (Tavily)     │ │     Embeddings   │
└─────────────────┘ └────────────────┘ └──────────────────┘
```

---

## Complete Query Flow

### Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                      USER INITIATES QUERY                            │
│                   "Compare our Q4 sales to industry"                │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 1: REST API ENDPOINT                                            │
│ POST /api/v1/query                                                   │
│ Body: {                                                              │
│   "question": "Compare our Q4 sales to industry",                   │
│   "session_id": "user_123_session_456"                              │
│ }                                                                    │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 2: SESSION MANAGEMENT                                           │
│                                                                      │
│ sessions = {}  # In-memory dict for demo                            │
│                                                                      │
│ if session_id in sessions:                                          │
│     state = sessions[session_id]  # Load existing state            │
│     state['messages'].append(HumanMessage(question))                │
│ else:                                                                │
│     state = create_new_state(session_id, question)                 │
│                                                                      │
│ Current State: {                                                    │
│   "question": "Compare our Q4 sales to industry",                  │
│   "session_id": "user_123_session_456",                            │
│   "messages": [HumanMessage("Compare...")],                        │
│   "rag_results": None,                                             │
│   "sql_results": None,                                             │
│   "web_results": None,                                             │
│   "reasoning_output": None,                                        │
│   "agents_used": [],                                               │
│   "final_answer": ""                                               │
│ }                                                                    │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 3: LANGGRAPH ENTRY - SUPERVISOR NODE                           │
│                                                                      │
│ def supervisor_node(state: AgentState) -> dict:                    │
│                                                                      │
│   # 3.1 Build analysis prompt                                      │
│   prompt = """                                                      │
│     Analyze this query and determine required agents.              │
│                                                                      │
│     Query: {question}                                              │
│     History: {messages}                                            │
│                                                                      │
│     Available agents:                                              │
│     - retrieval: Internal documents                                │
│     - sql: Database queries                                        │
│     - web_search: Internet search                                  │
│     - reasoning: Pure LLM reasoning                                │
│                                                                      │
│     Respond with JSON:                                             │
│     {{                                                              │
│       "agents_needed": [...],                                      │
│       "execution_strategy": "parallel|sequential",                 │
│       "reasoning": "..."                                           │
│     }}                                                              │
│   """                                                               │
│                                                                      │
│   # 3.2 Call LLM for analysis                                      │
│   response = llm_client.generate_structured(prompt, schema)        │
│                                                                      │
│   # 3.3 Supervisor Decision                                        │
│   decision = {                                                      │
│     "agents_needed": ["sql", "web_search"],                        │
│     "execution_strategy": "parallel",                              │
│     "reasoning": "Need internal sales data (SQL) and               │
│                   industry benchmarks (Web)"                        │
│   }                                                                 │
│                                                                      │
│   return {"agents_needed": decision["agents_needed"]}              │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 4: CONDITIONAL ROUTING (edges.py)                              │
│                                                                      │
│ def route_after_supervisor(state: AgentState) -> str:              │
│                                                                      │
│   agents_needed = state['agents_needed']  # ["sql", "web_search"] │
│                                                                      │
│   if len(agents_needed) == 1:                                      │
│       # Route to single agent directly                             │
│       return agents_needed[0] + "_node"                            │
│   else:                                                             │
│       # Multiple agents needed                                     │
│       return "multi_agent_executor"                                │
│                                                                      │
│ # Decision: Route to "multi_agent_executor"                        │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 5: MULTI-AGENT EXECUTOR                                        │
│                                                                      │
│ Executes agents in parallel (for this query: SQL + Web)            │
│                                                                      │
│ ┌────────────────────────────┐  ┌─────────────────────────────┐   │
│ │  Thread 1: SQL Agent       │  │  Thread 2: Web Search Agent │   │
│ │                            │  │                             │   │
│ │  Start: 0.0s              │  │  Start: 0.0s               │   │
│ └────────────────────────────┘  └─────────────────────────────┘   │
│          │                               │                          │
│          ▼                               ▼                          │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
        ┌────────────────────┴────────────────────┐
        │                                         │
        ▼                                         ▼
┌──────────────────────────┐         ┌────────────────────────────┐
│ STEP 5A: SQL AGENT       │         │ STEP 5B: WEB SEARCH AGENT  │
│                          │         │                            │
│ 5A.1 Analyze Question   │         │ 5B.1 Query Optimization   │
│ "Need Q4 sales data"    │         │ "Q4 sales industry 2025"  │
│                          │         │                            │
│ 5A.2 Generate SQL       │         │ 5B.2 Search Execution     │
│ ```sql                  │         │ API: Tavily               │
│ SELECT                   │         │ Query: "Q4 2024 sales     │
│   SUM(revenue) as total │         │         industry          │
│ FROM sales               │         │         benchmark 2025"   │
│ WHERE quarter = 4        │         │                            │
│   AND year = 2024        │         │ 5B.3 Get Results          │
│ ```                      │         │ • TechCrunch article      │
│                          │         │ • Industry report         │
│ 5A.3 Validate SQL       │         │ • Market analysis         │
│ ✓ Only SELECT           │         │                            │
│ ✓ Safe query            │         │ 5B.4 Filter & Extract     │
│                          │         │ Extract: "Industry avg    │
│ 5A.4 Execute Query      │         │  Q4 sales: $3.5M"         │
│ Database: PostgreSQL     │         │                            │
│ Result: [                │         │ 5B.5 Format Results       │
│   {"total": 4200000}     │         │ {                          │
│ ]                        │         │   "sources": [             │
│                          │         │     {                      │
│ 5A.5 Format Results     │         │       "title": "...",      │
│ {                        │         │       "url": "...",        │
│   "query": "...",        │         │       "snippet": "...",    │
│   "results": {           │         │       "date": "2025-01"    │
│     "total_sales":       │         │     }                      │
│       4200000            │         │   ],                       │
│   },                     │         │   "key_info":              │
│   "formatted": "Q4       │         │     "Industry avg: $3.5M"  │
│     sales: $4.2M"        │         │ }                          │
│ }                        │         │                            │
│                          │         │                            │
│ Complete: 2.1s          │         │ Complete: 3.4s            │
└──────────────────────────┘         └────────────────────────────┘
        │                                         │
        │                                         │
        └────────────────┬────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 6: COLLECT AGENT RESULTS                                       │
│                                                                      │
│ State Updated:                                                      │
│ {                                                                    │
│   "question": "Compare our Q4 sales to industry",                  │
│   "sql_results": {                                                  │
│     "query": "SELECT SUM(revenue)...",                             │
│     "results": {"total_sales": 4200000},                           │
│     "formatted": "Q4 sales: $4.2M"                                 │
│   },                                                                │
│   "web_results": {                                                  │
│     "sources": [...],                                              │
│     "key_info": "Industry avg: $3.5M"                              │
│   },                                                                │
│   "agents_used": ["sql", "web_search"],                            │
│   "rag_results": None,                                             │
│   "reasoning_output": None                                         │
│ }                                                                    │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 7: ROUTING TO SYNTHESIZER                                      │
│                                                                      │
│ def should_synthesize(state: AgentState) -> str:                   │
│                                                                      │
│   agents_used = state['agents_used']  # ["sql", "web_search"]     │
│                                                                      │
│   if len(agents_used) > 1:                                         │
│       return "synthesizer"  # Multiple agents = need synthesis     │
│   else:                                                             │
│       return "output"  # Single agent = direct output              │
│                                                                      │
│ # Decision: Route to "synthesizer"                                 │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 8: SYNTHESIZER AGENT                                           │
│                                                                      │
│ def synthesizer_node(state: AgentState) -> dict:                   │
│                                                                      │
│   # 8.1 Gather all agent results                                   │
│   sql_data = state.get('sql_results')                              │
│   web_data = state.get('web_results')                              │
│   rag_data = state.get('rag_results')                              │
│   reasoning = state.get('reasoning_output')                        │
│                                                                      │
│   # 8.2 Build synthesis prompt                                     │
│   prompt = """                                                      │
│     Synthesize a comprehensive answer from these sources.          │
│                                                                      │
│     User Question: {question}                                      │
│                                                                      │
│     Data from SQL Agent (Internal Database):                       │
│     {sql_data}                                                      │
│                                                                      │
│     Data from Web Search (External):                               │
│     {web_data}                                                      │
│                                                                      │
│     Instructions:                                                   │
│     1. Combine information from all sources coherently             │
│     2. Cite sources clearly ([1], [2], etc.)                       │
│     3. Highlight key insights                                      │
│     4. Note any conflicts between sources                          │
│     5. Provide actionable conclusion                               │
│   """                                                               │
│                                                                      │
│   # 8.3 Generate synthesized answer                                │
│   response = llm_client.generate(prompt)                           │
│                                                                      │
│   # 8.4 Add citations                                              │
│   final_answer = citation_manager.add_citations(                   │
│       response,                                                     │
│       sources={                                                     │
│           "sql": sql_data,                                         │
│           "web": web_data                                          │
│       }                                                             │
│   )                                                                 │
│                                                                      │
│   # 8.5 Result                                                     │
│   synthesized_answer = """                                          │
│     Our Q4 2024 sales reached $4.2M [1], which exceeds the        │
│     industry average of $3.5M [2] by 20%. This represents         │
│     strong market performance and positions us in the top          │
│     quartile of competitors.                                       │
│                                                                      │
│     Key Insights:                                                  │
│     • 20% above industry average                                   │
│     • $700K competitive advantage                                  │
│     • Outperforming market trends                                  │
│                                                                      │
│     Sources:                                                        │
│     [1] Internal Sales Database (Q4 2024)                          │
│     [2] TechCrunch Industry Report, Jan 2025                       │
│   """                                                               │
│                                                                      │
│   return {"final_answer": synthesized_answer}                      │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 9: OUTPUT NODE                                                 │
│                                                                      │
│ def output_node(state: AgentState) -> dict:                        │
│                                                                      │
│   # 9.1 Format final response                                      │
│   response = {                                                      │
│       "answer": state['final_answer'],                             │
│       "sources": extract_sources(state),                           │
│       "agents_used": state['agents_used'],                         │
│       "metadata": {                                                 │
│           "session_id": state['session_id'],                       │
│           "timestamp": datetime.now().isoformat(),                 │
│           "execution_time": "3.8s"                                 │
│       }                                                             │
│   }                                                                 │
│                                                                      │
│   # 9.2 Update session state in memory                             │
│   state['messages'].append(AIMessage(response['answer']))          │
│   sessions[state['session_id']] = state                            │
│                                                                      │
│   return response                                                   │
│                                                                      │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ STEP 10: REST API RESPONSE                                          │
│                                                                      │
│ HTTP 200 OK                                                         │
│ Content-Type: application/json                                      │
│                                                                      │
│ {                                                                    │
│   "answer": "Our Q4 2024 sales reached $4.2M [1]...",              │
│   "sources": [                                                      │
│     {                                                               │
│       "type": "sql",                                               │
│       "description": "Internal Sales Database",                    │
│       "query": "SELECT SUM(revenue)..."                            │
│     },                                                              │
│     {                                                               │
│       "type": "web",                                               │
│       "title": "TechCrunch Industry Report",                       │
│       "url": "https://...",                                        │
│       "date": "2025-01-15"                                         │
│     }                                                               │
│   ],                                                                │
│   "agents_used": ["sql", "web_search", "synthesizer"],            │
│   "metadata": {                                                     │
│     "session_id": "user_123_session_456",                          │
│     "timestamp": "2025-02-10T10:30:45Z",                           │
│     "execution_time": "3.8s"                                       │
│   }                                                                 │
│ }                                                                    │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Component Details

### 1. REST API Layer (`main.py`)

**Responsibilities:**

- Expose HTTP endpoints for client interaction
- Handle request validation
- Manage sessions (in-memory for demo)
- Invoke LangGraph workflow
- Format and return responses

**Components:**

- FastAPI application instance
- Session storage (Python dict)
- Request/Response models
- Error handlers

**Dependencies:**

- `orchestration/graph.py` (LangGraph workflow)
- `config/settings.py` (Configuration)
- `utils/logging.py` (Logging)

---

### 2. Orchestration Layer

#### 2.1 LangGraph Workflow (`graph.py`)

**Responsibilities:**

- Define state graph structure
- Register all nodes (agents)
- Define conditional edges (routing logic)
- Compile executable workflow

**Graph Structure:**

```
START
  ↓
supervisor_node
  ↓
conditional_routing
  ├→ single_agent_path
  │   ├→ rag_node
  │   ├→ sql_node
  │   ├→ web_search_node
  │   └→ reasoning_node
  │       ↓
  │     output_node → END
  │
  └→ multi_agent_path
      ↓
    execute_agents (parallel)
      ├→ rag_node
      ├→ sql_node
      ├→ web_search_node
      └→ reasoning_node
      ↓
    synthesizer_node
      ↓
    output_node → END
```

#### 2.2 Supervisor (`supervisor.py`)

**Responsibilities:**

- Query analysis
- Agent selection
- Execution strategy determination

**Input:** AgentState with user question
**Output:** List of agents needed, execution strategy

**Decision Process:**

1. Analyze question type (factual, analytical, current events, etc.)
2. Identify information sources needed
3. Map sources to agents
4. Check for dependencies between agents
5. Return routing decision

**Example Decisions:**

```
Query: "What's our vacation policy?"
→ agents_needed: ["retrieval"]
→ strategy: "single"

Query: "Latest AI regulations"
→ agents_needed: ["web_search"]
→ strategy: "single"

Query: "Compare our sales to competitors"
→ agents_needed: ["sql", "web_search"]
→ strategy: "parallel"

Query: "Summarize our policy and industry trends"
→ agents_needed: ["retrieval", "web_search", "reasoning"]
→ strategy: "sequential"
```

#### 2.3 State Management (`state.py`)

**State Schema:**

```python
class AgentState(TypedDict):
    # Input
    question: str
    session_id: str
    
    # Conversation History
    messages: Annotated[list[BaseMessage], operator.add]
    
    # Agent Results (Optional, populated by agents)
    rag_results: Optional[list[Document]]
    sql_results: Optional[dict]
    web_results: Optional[list[dict]]
    reasoning_output: Optional[str]
    
    # Orchestration
    agents_needed: Optional[list[str]]
    execution_strategy: Optional[str]
    agents_used: Annotated[list[str], operator.add]
    
    # Output
    final_answer: str
    
    # Metadata
    timestamp: str
    turn_count: int
```

**State Evolution Through Flow:**

```
Initial State:
{
  "question": "...",
  "session_id": "...",
  "messages": [HumanMessage(...)],
  "rag_results": None,
  "sql_results": None,
  ...
}

After Supervisor:
{
  ...previous state,
  "agents_needed": ["sql", "web_search"],
  "execution_strategy": "parallel"
}

After Agents Execute:
{
  ...previous state,
  "sql_results": {...},
  "web_results": {...},
  "agents_used": ["sql", "web_search"]
}

After Synthesizer:
{
  ...previous state,
  "final_answer": "...",
  "agents_used": ["sql", "web_search", "synthesizer"]
}
```

---

### 3. Agent Layer

#### 3.1 Base Agent (`agents/base.py`)

**Abstract Interface:**

```python
class BaseAgent(ABC):
    def __init__(self, llm_client, config):
        self.llm_client = llm_client
        self.config = config
        self.logger = get_logger(self.__class__.__name__)
    
    @abstractmethod
    def execute(self, state: AgentState, task_description: str) -> dict:
        """Main execution method"""
        pass
    
    def _validate_input(self, state: AgentState) -> bool:
        """Validate state has required fields"""
        pass
    
    def _handle_error(self, error: Exception) -> dict:
        """Standardized error handling"""
        pass
```

#### 3.2 RAG Agent (`agents/retriever/agent.py`)

**Flow:**

```
1. Input: User question + conversation context
   ↓
2. Query Reformulation (if needed based on context)
   ↓
3. Generate Embedding
   ↓
4. Vector Similarity Search (pgvector)
   ↓
5. Filter by Relevance Threshold
   ↓
6. Format Results
   ↓
7. Return: {"rag_results": [...], "agents_used": ["retrieval"]}
```

**Data Flow:**

```
Question: "What about contractors?"
Context: [Previous: "vacation policy"]
   ↓
Reformulated: "Do contractors follow same vacation policy?"
   ↓
Embedding: [0.123, -0.456, ...] (1536 dims)
   ↓
pgvector Query:
  SELECT content, metadata
  FROM documents
  ORDER BY embedding <=> query_embedding
  LIMIT 5
   ↓
Results:
  [
    {content: "Contractors follow FTE policies...", score: 0.92},
    {content: "Vacation accrual for contractors...", score: 0.87},
    ...
  ]
   ↓
Filtered (score > 0.7): 3 documents
   ↓
Return to state
```

**Dependencies:**

- `storage/vector_store.py` (pgvector access)
- `api/embedding_clients.py` (query embedding)
- `api/llm_clients.py` (query reformulation)

#### 3.3 SQL Agent (`agents/sql/agent.py`)

**Flow:**

```
1. Input: User question
   ↓
2. Understand Data Need
   ↓
3. Generate SQL Query (LLM with schema context)
   ↓
4. Validate SQL (safety checks)
   ↓
5. Execute Query (PostgreSQL)
   ↓
6. Format Results
   ↓
7. Return: {"sql_results": {...}, "agents_used": ["sql"]}
```

**Data Flow:**

```
Question: "Show Q4 sales"
   ↓
LLM Prompt:
  """
  Database Schema:
    sales (id, quarter, year, revenue, region)
    
  Question: Show Q4 sales
  
  Generate SQL (SELECT only):
  """
   ↓
Generated SQL:
  SELECT SUM(revenue) as total
  FROM sales
  WHERE quarter = 4 AND year = 2024
   ↓
Validation:
  ✓ Only SELECT
  ✓ No DROP/DELETE/UPDATE
  ✓ Safe query
   ↓
Execute → Result: [{"total": 4200000}]
   ↓
Format: "Q4 2024 sales: $4.2M"
   ↓
Return to state
```

**Safety Measures:**

- Only SELECT queries allowed
- SQL parsing to detect dangerous operations
- Query timeout (30s)
- Row limit (1000 rows max)
- Connection pooling

**Dependencies:**

- `storage/database.py` (PostgreSQL access)
- `api/llm_clients.py` (SQL generation)

#### 3.4 Web Search Agent (`agents/web_search/agent.py`)

**Flow:**

```
1. Input: User question + context
   ↓
2. Query Optimization (search-friendly reformulation)
   ↓
3. Execute Search (Tavily API)
   ↓
4. Filter Results (quality, relevance, recency)
   ↓
5. Extract Key Information
   ↓
6. Return: {"web_results": [...], "agents_used": ["web_search"]}
```

**Data Flow:**

```
Question: "Latest AI regulations"
   ↓
Optimized Query: "AI regulations 2025"
   ↓
Tavily API Request:
  POST https://api.tavily.com/search
  {
    "query": "AI regulations 2025",
    "search_depth": "advanced",
    "max_results": 5
  }
   ↓
Raw Results:
  [
    {title: "EU AI Act", url: "...", snippet: "...", date: "2025-01"},
    {title: "US AI Policy", url: "...", snippet: "...", date: "2024-12"},
    ...
  ]
   ↓
Filter:
  • Score by relevance (keyword matching)
  • Check domain credibility (.gov, major news)
  • Prefer recent (< 30 days for news queries)
   ↓
Extract Key Info (LLM):
  "EU AI Act passed in Jan 2025, requires safety testing..."
   ↓
Return to state
```

**Dependencies:**

- `agents/web_search/search_apis.py` (Tavily client)
- `api/llm_clients.py` (info extraction)

#### 3.5 Reasoning Agent (`agents/reasoning/agent.py`)

**Flow:**

```
1. Input: User question + available context from other agents
   ↓
2. Build Comprehensive Prompt
   ↓
3. LLM Reasoning (no tool calls)
   ↓
4. Generate Response
   ↓
5. Return: {"reasoning_output": "...", "agents_used": ["reasoning"]}
```

**Use Cases:**

- Pure knowledge questions ("Explain quantum computing")
- Analysis of data from other agents
- Comparisons and synthesis
- Conceptual questions

**Data Flow:**

```
Question: "Compare approach A vs B"
Context from other agents: 
  - RAG: Info about approach A
  - Web: Info about approach B
   ↓
LLM Prompt:
  """
  Analyze and compare these approaches.
  
  Approach A: {rag_context}
  Approach B: {web_context}
  
  Provide:
  1. Key differences
  2. Pros/cons of each
  3. Recommendation
  """
   ↓
LLM Response: Detailed comparison
   ↓
Return to state
```

**Dependencies:**

- `api/llm_clients.py` (only dependency)

#### 3.6 Synthesizer Agent (`agents/synthesizer/agent.py`)

**Flow:**

```
1. Input: State with multiple agent results
   ↓
2. Gather All Results
   ↓
3. Build Synthesis Prompt
   ↓
4. Generate Coherent Answer
   ↓
5. Add Citations
   ↓
6. Return: {"final_answer": "..."}
```

**Data Flow:**

```
Input State:
{
  "question": "Compare our sales to industry",
  "sql_results": "Our Q4: $4.2M",
  "web_results": "Industry avg: $3.5M",
  "agents_used": ["sql", "web_search"]
}
   ↓
Synthesis Prompt:
  """
  Combine these sources into comprehensive answer:
  
  Question: {question}
  
  Internal Data (SQL): {sql_results}
  External Data (Web): {web_results}
  
  Synthesize with:
  - Clear narrative
  - Citations [1], [2]
  - Key insights
  - Conclusion
  """
   ↓
LLM Generated Answer:
  "Our Q4 sales ($4.2M) exceed industry average ($3.5M) by 20%..."
   ↓
Citation Manager:
  Add source references
  Build source list
   ↓
Final Answer with Citations:
  """
  Our Q4 sales reached $4.2M [1], exceeding industry average 
  of $3.5M [2] by 20%.
  
  Sources:
  [1] Internal Sales Database
  [2] Industry Report, TechCrunch
  """
   ↓
Return to state
```

**Dependencies:**

- `api/llm_clients.py` (synthesis)
- `agents/synthesizer/citation_manager.py` (citations)

---

## REST API Specifications

### Base URL

```
http://localhost:8000/api/v1
```

### Authentication

**None** (Demo - no auth required)

---

### Endpoint 1: Process Query

**POST /query**

Process a user query through the multi-agent system.

**Request:**

```http
POST /api/v1/query
Content-Type: application/json

{
  "question": "Compare our Q4 sales to industry benchmarks",
  "session_id": "user_123_session_456",
  "config": {
    "max_agents": 5,
    "timeout": 30
  }
}
```

**Request Schema:**

```json
{
  "question": "string (required) - User's question",
  "session_id": "string (optional) - Session identifier, auto-generated if not provided",
  "config": {
    "max_agents": "integer (optional, default: 5) - Max agents to invoke",
    "timeout": "integer (optional, default: 30) - Timeout in seconds",
    "stream": "boolean (optional, default: false) - Stream response"
  }
}
```

**Response (Success):**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "answer": "Our Q4 2024 sales reached $4.2M [1], which exceeds the industry average of $3.5M [2] by 20%. This represents strong market performance...",
  "sources": [
    {
      "type": "sql",
      "description": "Internal Sales Database",
      "query": "SELECT SUM(revenue) FROM sales WHERE quarter=4 AND year=2024",
      "result_summary": "Total Q4 sales: $4,200,000"
    },
    {
      "type": "web",
      "title": "Q4 2024 Tech Industry Sales Report",
      "url": "https://techcrunch.com/2025/01/15/q4-sales-report",
      "snippet": "Industry average Q4 sales reached $3.5M...",
      "date": "2025-01-15"
    }
  ],
  "agents_used": ["sql", "web_search", "synthesizer"],
  "metadata": {
    "session_id": "user_123_session_456",
    "timestamp": "2025-02-10T10:30:45.123Z",
    "execution_time_ms": 3842,
    "turn_number": 1,
    "tokens_used": {
      "prompt": 1250,
      "completion": 380,
      "total": 1630
    }
  }
}
```

**Response (Error):**

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json

{
  "error": {
    "code": "INVALID_QUERY",
    "message": "Question cannot be empty",
    "details": {
      "field": "question",
      "constraint": "min_length: 1"
    }
  }
}
```

**Error Codes:**

- `400` - Bad Request (invalid input)
- `500` - Internal Server Error (agent failure, LLM API error)
- `503` - Service Unavailable (dependencies down)
- `504` - Gateway Timeout (query timeout exceeded)

---

### Endpoint 2: Get Session

**GET /session/{session_id}**

Retrieve conversation history and state for a session.

**Request:**

```http
GET /api/v1/session/user_123_session_456
```

**Response:**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "session_id": "user_123_session_456",
  "created_at": "2025-02-10T10:25:00Z",
  "last_activity": "2025-02-10T10:30:45Z",
  "turn_count": 3,
  "messages": [
    {
      "role": "user",
      "content": "What's our vacation policy?",
      "timestamp": "2025-02-10T10:25:10Z"
    },
    {
      "role": "assistant",
      "content": "Our vacation policy offers...",
      "timestamp": "2025-02-10T10:25:15Z",
      "agents_used": ["retrieval"]
    },
    {
      "role": "user",
      "content": "What about contractors?",
      "timestamp": "2025-02-10T10:26:00Z"
    },
    {
      "role": "assistant",
      "content": "Contractors follow the same policy...",
      "timestamp": "2025-02-10T10:26:05Z",
      "agents_used": ["retrieval"]
    }
  ],
  "metadata": {
    "total_queries": 2,
    "agents_usage": {
      "retrieval": 2,
      "sql": 0,
      "web_search": 0,
      "reasoning": 0,
      "synthesizer": 0
    }
  }
}
```

---

### Endpoint 3: Health Check

**GET /health**

Check API and dependencies health.

**Request:**

```http
GET /api/v1/health
```

**Response:**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "status": "healthy",
  "timestamp": "2025-02-10T10:30:00Z",
  "components": {
    "api": {
      "status": "up"
    },
    "database": {
      "status": "up",
      "latency_ms": 12
    },
    "vector_store": {
      "status": "up",
      "latency_ms": 8
    },
    "llm_client": {
      "status": "up",
      "provider": "openai"
    },
    "search_api": {
      "status": "up",
      "provider": "tavily"
    }
  }
}
```

**Response (Degraded):**

```http
HTTP/1.1 503 Service Unavailable
Content-Type: application/json

{
  "status": "degraded",
  "timestamp": "2025-02-10T10:30:00Z",
  "components": {
    "api": {
      "status": "up"
    },
    "database": {
      "status": "down",
      "error": "Connection timeout"
    },
    ...
  }
}
```

---

### Endpoint 4: Clear Session

**DELETE /session/{session_id}**

Clear session history (demo endpoint).

**Request:**

```http
DELETE /api/v1/session/user_123_session_456
```

**Response:**

```http
HTTP/1.1 204 No Content
```

---

### Endpoint 5: Document Ingestion (Future/Separate)

**POST /documents/ingest**

Ingest documents into the vector store (separate ingestion API).

**Request:**

```http
POST /api/v1/documents/ingest
Content-Type: multipart/form-data

file: employee_handbook.pdf
metadata: {
  "category": "HR",
  "version": "2025-01"
}
```

**Response:**

```http
HTTP/1.1 202 Accepted
Content-Type: application/json

{
  "job_id": "ingest_789",
  "status": "processing",
  "document_id": "doc_456",
  "estimated_completion": "2025-02-10T10:35:00Z"
}
```

**Note:** Document ingestion is **separate** from query flow and can be implemented as background job.

---

## Data Flow & State Management

### Session Management (In-Memory for Demo)

**Storage:**

```python
# Global in-memory store
sessions: Dict[str, AgentState] = {}

# Session lifecycle
def get_or_create_session(session_id: str) -> AgentState:
    if session_id not in sessions:
        sessions[session_id] = {
            "session_id": session_id,
            "messages": [],
            "turn_count": 0,
            # ... initialize empty state
        }
    return sessions[session_id]

def update_session(session_id: str, state: AgentState):
    sessions[session_id] = state

def clear_session(session_id: str):
    if session_id in sessions:
        del sessions[session_id]
```

**Session State Evolution:**

```
Turn 1:
{
  "session_id": "abc123",
  "messages": [
    HumanMessage("What's our vacation policy?"),
    AIMessage("Our vacation policy...")
  ],
  "turn_count": 1,
  "rag_results": [...],
  ...
}

Turn 2 (same session):
{
  "session_id": "abc123",
  "messages": [
    HumanMessage("What's our vacation policy?"),
    AIMessage("Our vacation policy..."),
    HumanMessage("What about contractors?"),  # ← New
    AIMessage("Contractors follow...")        # ← New
  ],
  "turn_count": 2,
  "rag_results": [...updated...],
  ...
}
```

### State Accumulation Pattern

**Annotated Fields (Append):**

```python
# In state.py
messages: Annotated[list[BaseMessage], operator.add]
agents_used: Annotated[list[str], operator.add]

# Behavior:
# Turn 1: agents_used = ["retrieval"]
# Turn 2: agents_used = ["retrieval", "retrieval"]  # Accumulated
```

**Regular Fields (Replace):**

```python
question: str  # Replaced each turn
final_answer: str  # Replaced each turn
```

**Optional Fields (Conditional):**

```python
rag_results: Optional[list]  # Only populated if RAG agent runs
sql_results: Optional[dict]  # Only populated if SQL agent runs
```

---

## Agent Coordination

### Single-Agent Flow

```
User: "What's our vacation policy?"
   ↓
Supervisor: "Need retrieval agent only"
   ↓
Direct Route → RAG Agent
   ↓
RAG Agent executes
   ↓
Skip Synthesizer (single source)
   ↓
Output → User

Total time: ~2 seconds
```

### Multi-Agent Parallel Flow

```
User: "Compare our sales to industry"
   ↓
Supervisor: "Need SQL + Web Search (parallel)"
   ↓
┌────────────────┬────────────────┐
│  SQL Agent     │  Web Agent     │
│  (Thread 1)    │  (Thread 2)    │
│  ~2s           │  ~3s           │
└────────────────┴────────────────┘
   ↓ (both complete, wait for slowest)
Synthesizer combines results
   ↓
Output → User

Total time: ~3s (max of parallel) + synthesis (~1s) = ~4s
```

### Multi-Agent Sequential Flow

```
User: "Analyze our policy vs competitors, then recommend changes"
   ↓
Supervisor: "Need RAG → Web → Reasoning (sequential, dependencies)"
   ↓
RAG Agent: Get our policy
   ↓ (pass results to next)
Web Agent: Get competitor policies
   ↓ (pass combined results)
Reasoning Agent: Analyze + Recommend
   ↓
Synthesizer: Format recommendations
   ↓
Output → User

Total time: ~2s + ~3s + ~2s + ~1s = ~8s
```

### Execution Strategy Decision Matrix

| Query Type | Agents Needed | Strategy | Reason |
|------------|---------------|----------|---------|
| Simple factual | 1 | Single | One source sufficient |
| Comparison (independent) | 2+ | Parallel | No dependencies |
| Analysis requiring multiple sources | 2+ | Parallel | Independent data gathering |
| Multi-step reasoning | 2+ | Sequential | Each step depends on previous |
| Synthesis of diverse sources | 3+ | Parallel + Synthesizer | Combine independent sources |

---

## Storage Architecture

### PostgreSQL Schema

**Tables:**

**1. documents (for vector store)**

```sql
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    embedding vector(1536),  -- pgvector extension
    metadata JSONB,
    source VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Vector similarity index
CREATE INDEX ON documents 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

**2. sales (example for SQL agent)**

```sql
CREATE TABLE sales (
    id SERIAL PRIMARY KEY,
    quarter INTEGER,
    year INTEGER,
    revenue DECIMAL(12, 2),
    region VARCHAR(100),
    product VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_sales_quarter_year ON sales(quarter, year);
```

**3. sessions (future, for persistent sessions)**

```sql
CREATE TABLE sessions (
    session_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255),
    state JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    last_activity TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_sessions_user ON sessions(user_id);
CREATE INDEX idx_sessions_activity ON sessions(last_activity);
```

### Vector Store Operations

**Similarity Search:**

```sql
-- Find top 5 similar documents
SELECT 
    id,
    content,
    metadata,
    1 - (embedding <=> $1::vector) as similarity
FROM documents
WHERE 1 - (embedding <=> $1::vector) > 0.7  -- Threshold
ORDER BY embedding <=> $1::vector
LIMIT 5;
```

**Parameters:**

- `$1`: Query embedding (vector)
- Operator `<=>`: Cosine distance
- `1 - distance`: Convert to similarity score
- Filter: Only results above 0.7 similarity

### Connection Management

**Connection Pooling:**

```python
# In storage/database.py
from psycopg2.pool import SimpleConnectionPool

pool = SimpleConnectionPool(
    minconn=1,
    maxconn=10,
    host=settings.postgres_host,
    database=settings.postgres_db,
    user=settings.postgres_user,
    password=settings.postgres_password
)

# Usage
def execute_query(sql, params):
    conn = pool.getconn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        pool.putconn(conn)
```

---

## Deployment Architecture

### Local Development

```
┌─────────────────────────────────────┐
│  Developer Machine                   │
│  ┌──────────────────────────────┐  │
│  │  FastAPI (port 8000)         │  │
│  │  - Reload on code change     │  │
│  │  - Debug logging enabled     │  │
│  └──────────────────────────────┘  │
│  ┌──────────────────────────────┐  │
│  │  PostgreSQL (Docker)         │  │
│  │  - Port 5432                 │  │
│  │  - pgvector enabled          │  │
│  └──────────────────────────────┘  │
└─────────────────────────────────────┘
```

**Start command:**

```bash
# Terminal 1: Start PostgreSQL
docker-compose up postgres

# Terminal 2: Start API
uvicorn src.main:app --reload --port 8000
```

### Demo/Staging Deployment

```
┌──────────────────────────────────────────┐
│  Cloud VM / Container                     │
│  ┌────────────────────────────────────┐  │
│  │  Nginx (Reverse Proxy)             │  │
│  │  - Port 80 → 8000                  │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │  Gunicorn + FastAPI                │  │
│  │  - Workers: 4                      │  │
│  │  - Port 8000                       │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │  PostgreSQL                        │  │
│  │  - Separate container/service      │  │
│  └────────────────────────────────────┘  │
└──────────────────────────────────────────┘
```

**Docker Compose:**

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - POSTGRES_URL=postgresql://user:pass@postgres:5432/db
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:
      - postgres
  
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      - POSTGRES_DB=multiagent_db
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  pgdata:
```

---

## Sequence Diagrams

### Simple Single-Agent Query

```
Client          API           Supervisor      RAG Agent      Vector DB
  │              │                │               │              │
  │──Query──────>│                │               │              │
  │              │                │               │              │
  │              │──Invoke───────>│               │              │
  │              │   Graph        │               │              │
  │              │                │               │              │
  │              │                │──Route───────>│              │
  │              │                │  (retrieval)  │              │
  │              │                │               │              │
  │              │                │               │──Search─────>│
  │              │                │               │   (embed +   │
  │              │                │               │    query)    │
  │              │                │               │              │
  │              │                │               │<─Results─────│
  │              │                │               │   (top 5)    │
  │              │                │               │              │
  │              │                │<─Return───────│              │
  │              │                │  results      │              │
  │              │                │               │              │
  │              │<─Response──────│               │              │
  │              │   (answer)     │               │              │
  │              │                │               │              │
  │<─Response────│                │               │              │
  │   200 OK     │                │               │              │
  │              │                │               │              │
```

### Complex Multi-Agent Query with Synthesis

```
Client    API    Supervisor  SQL Agent  Web Agent  Synthesizer  LLM API
  │        │         │          │          │           │           │
  │──────>│         │          │          │           │           │
  │ Query  │         │          │          │           │           │
  │        │         │          │          │           │           │
  │        │────────>│          │          │           │           │
  │        │ Invoke  │          │          │           │           │
  │        │         │          │          │           │           │
  │        │         │─Analyze─>│          │           │           │
  │        │         │  Query  LLM         │           │           │
  │        │         │          │          │           │           │
  │        │         │<─Need────│          │           │           │
  │        │         │ SQL+Web  │          │           │           │
  │        │         │          │          │           │           │
  │        │         │──Route──>│          │           │           │
  │        │         │ (parallel)──────────>│          │           │
  │        │         │          │          │           │           │
  │        │         │          │──Gen SQL>│           │           │
  │        │         │          │     LLM  │           │           │
  │        │         │          │          │           │           │
  │        │         │          │──Query──>│           │           │
  │        │         │          │   DB     │           │           │
  │        │         │          │          │           │           │
  │        │         │          │          │─Search───>│           │
  │        │         │          │          │  Tavily   │           │
  │        │         │          │          │           │           │
  │        │         │          │<Results──│           │           │
  │        │         │          │          │           │           │
  │        │         │          │          │<Results───│           │
  │        │         │          │          │           │           │
  │        │         │<─────────┴──────────┘           │           │
  │        │         │  Both complete                  │           │
  │        │         │                                 │           │
  │        │         │─────────────────────────────────>│          │
  │        │         │  Route to Synthesizer           │           │
  │        │         │                                 │           │
  │        │         │                                 │──Combine─>│
  │        │         │                                 │   LLM     │
  │        │         │                                 │           │
  │        │         │                                 │<Answer────│
  │        │         │                                 │           │
  │        │         │<────────────────────────────────│           │
  │        │         │  Final answer with citations    │           │
  │        │         │                                 │           │
  │        │<────────│                                 │           │
  │        │ Response│                                 │           │
  │        │         │                                 │           │
  │<───────│         │                                 │           │
  │ 200 OK │         │                                 │           │
  │        │         │                                 │           │
```

---

## Error Handling Flow

```
User Query
   ↓
API Validation
   ├─ Valid → Continue
   └─ Invalid → 400 Bad Request
   ↓
Supervisor
   ├─ Success → Route to agents
   └─ LLM API Error → 503 Service Unavailable
   ↓
Agent Execution
   ├─ Agent Success → Continue
   ├─ Agent Timeout → Log, continue with partial results
   ├─ Agent Error → Log, return None for that agent
   └─ All Agents Failed → 500 Internal Error
   ↓
Synthesizer
   ├─ Has results → Synthesize
   └─ No results → Return error message
   ↓
Response to User
```

**Error Response Format:**

```json
{
  "error": {
    "code": "AGENT_EXECUTION_ERROR",
    "message": "SQL agent failed to generate query",
    "details": {
      "agent": "sql",
      "reason": "Invalid schema reference",
      "timestamp": "2025-02-10T10:30:45Z"
    },
    "recovery": {
      "partial_results": true,
      "agents_succeeded": ["web_search"],
      "answer": "Based on web search only: Industry average is $3.5M. Unable to retrieve internal sales data."
    }
  }
}
```

---

## Performance Characteristics

### Latency Breakdown (Typical Query)

**Simple Single-Agent Query:**

```
API Processing:        50ms
Supervisor Decision:   200ms (LLM call)
Agent Execution:       1-3s (varies by agent)
  - RAG:              ~1.5s (embed + search)
  - SQL:              ~2s (generate + query)
  - Web:              ~3s (search + extract)
  - Reasoning:        ~2s (LLM call)
Response Formatting:   50ms
────────────────────────────
Total:                 2-4s
```

**Multi-Agent with Synthesis:**

```
API Processing:        50ms
Supervisor Decision:   200ms
Parallel Agents:       3s (max of parallel agents)
Synthesizer:          1s (LLM call)
Response Formatting:   50ms
────────────────────────────
Total:                 4.3s
```

### Scalability Considerations

**Bottlenecks:**

1. **LLM API Rate Limits** - GEMINI limits
2. **PostgreSQL Connections** - Connection pool size
3. **Vector Search** - Index size affects query time
4. **In-Memory Sessions** - RAM limited (production needs DB)

**Optimization Strategies:**

1. Connection pooling (PostgreSQL)
2. Caching frequent queries (Redis in production)
3. Async agent execution (already implemented with threads)
4. LLM response streaming (future enhancement)

---

## Monitoring & Observability

### Key Metrics to Track

**Application Metrics:**

- Requests per minute
- Average response time
- Error rate (by endpoint, by agent)
- Agent usage distribution

**Agent Metrics:**

- Success rate per agent
- Average execution time per agent
- Fallback/retry count

**LLM Metrics:**

- Tokens used (prompt + completion)
- Cost per query
- API errors/rate limits

**Database Metrics:**

- Query latency
- Connection pool usage
- Vector search performance

### Logging Strategy

**Log Levels:**

```
DEBUG: Agent internal operations, state transitions
INFO:  Query start/end, agent selection, execution flow
WARN:  Agent failures, retries, degraded performance
ERROR: Critical failures, unhandled exceptions
```

**Log Format:**

```json
{
  "timestamp": "2025-02-10T10:30:45.123Z",
  "level": "INFO",
  "session_id": "user_123_session_456",
  "component": "supervisor",
  "message": "Routing to agents: ['sql', 'web_search']",
  "metadata": {
    "query": "Compare our sales...",
    "execution_strategy": "parallel"
  }
}
```

---

## Future Enhancements

### Phase 2 (Production)

- [ ] Persistent session storage (PostgreSQL)
- [ ] Redis caching layer
- [ ] Streaming responses
- [ ] Authentication & authorization
- [ ] Rate limiting per user
- [ ] Conversation summarization (for long sessions)

### Phase 3 (Advanced)

- [ ] Multi-user support
- [ ] Agent result caching
- [ ] Custom agent plugins
- [ ] A/B testing framework for prompts
- [ ] Fine-tuned models for specific agents
- [ ] Advanced observability (OpenTelemetry)

---

## Conclusion

This architecture provides a **scalable, maintainable foundation** for a multi-agent RAG system with:

✅ Clear separation of concerns (API, Orchestration, Agents, Storage)
✅ Flexible agent coordination (single, parallel, sequential)
✅ Intelligent routing via supervisor
✅ Multi-source information synthesis
✅ Comprehensive error handling
✅ Production-ready API design
✅ Observable and debuggable flows

The system is designed for **incremental development**:

1. Start with demo (in-memory sessions, basic agents)
2. Add production features (persistent storage, caching)
3. Scale with advanced features (streaming, fine-tuning)

Each component is **independently testable** and can be enhanced without affecting others.
