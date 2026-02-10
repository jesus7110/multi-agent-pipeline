# Multi-Agent RAG System - Architecture Diagram

## System Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                          USER REQUEST                               │
│                     "Compare our Q4 sales to                        │
│                      industry average"                              │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       FastAPI REST API                              │
│                    POST /api/v1/query                               │
│                                                                     │
│  • Request validation                                               │
│  • Session management                                               │
│  • State initialization                                             │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      LangGraph Workflow                             │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    SUPERVISOR NODE                           │   │
│  │                                                              │   │
│  │  • Analyzes query with LLM                                   │   │
│  │  • Determines needed agents: ["sql", "web_search"]           │   │
│  │  • Chooses execution strategy: "parallel"                    │   │
│  │  • Provides reasoning                                        │   │
│  └──────────────────┬───────────────────────────────────────────┘   │
│                     │                                               │
│                     ▼                                               │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │              EXECUTE AGENTS NODE                             │   │
│  │                                                              │   │
│  │  ┌─────────────────┐         ┌──────────────────┐            │   │
│  │  │   SQL AGENT     │         │ WEB SEARCH AGENT │            │   │
│  │  │                 │         │                  │            │   │
│  │  │ 1. Generate SQL │         │ 1. Optimize query│            │   │
│  │  │ 2. Validate     │         │ 2. Search web    │            │   │
│  │  │ 3. Execute      │         │ 3. Filter results│            │   │
│  │  │ 4. Format       │         │ 4. Rank by quality│           │   │
│  │  │                 │         │                  │            │   │
│  │  │ Result:         │         │ Result:          │            │   │
│  │  │ Q4: $4.2M       │         │ Industry: $3.5M  │            │   │
│  │  └─────────────────┘         └──────────────────┘            │   │
│  └──────────────────┬───────────────────────────────────────────┘   │
│                     │                                               │
│                     ▼                                               │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                 SYNTHESIZER NODE                             │   │
│  │                                                              │   │
│  │  • Combines results from SQL and Web Search                  │   │
│  │  • Generates coherent answer                                 │   │
│  │  • Adds citations [1], [2]                                   │   │
│  │  • Provides final answer                                     │   │
│  └──────────────────┬───────────────────────────────────────────┘   │
│                     │                                               │
│                     ▼                                               │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    OUTPUT NODE                               │   │
│  │                                                              │   │
│  │  • Formats final response                                    │   │
│  │  • Adds metadata                                             │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                     │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         RESPONSE                                    │
│                                                                     │
│  {                                                                  │
│    "answer": "Our Q4 2024 sales reached $4.2M [1], which            │
│               exceeds the industry average of $3.5M [2] by 20%...", │
│    "sources": [                                                     │
│      {"type": "database", "source": "Internal Database"},           │
│      {"type": "web", "source": "Industry Report", "url": "..."}     │
│    ],                                                               │
│    "agents_used": ["sql", "web_search", "synthesizer"],             │
│    "metadata": {...}                                                │
│  }                                                                  │
└─────────────────────────────────────────────────────────────────────┘
```

## Agent Capabilities

```
┌──────────────────┐
│   RAG AGENT      │
├──────────────────┤
│ Data Source:     │
│ • Vector DB      │
│   (pgvector)     │
│                  │
│ Use Cases:       │
│ • Policies       │
│ • Procedures     │
│ • Documentation  │
│ • Knowledge base │
└──────────────────┘

┌──────────────────┐
│   SQL AGENT      │
├──────────────────┤
│ Data Source:     │
│ • PostgreSQL     │
│                  │
│ Use Cases:       │
│ • Sales data     │
│ • Analytics      │
│ • Metrics        │
│ • Reports        │
└──────────────────┘

┌──────────────────┐
│ WEB SEARCH AGENT │
├──────────────────┤
│ Data Source:     │
│ • Tavily API     │
│                  │
│ Use Cases:       │
│ • Current events │
│ • Industry data  │
│ • Benchmarks     │
│ • External info  │
└──────────────────┘

┌──────────────────┐
│ REASONING AGENT  │
├──────────────────┤
│ Data Source:     │
│ • LLM knowledge  │
│                  │
│ Use Cases:       │
│ • Explanations   │
│ • Analysis       │
│ • Comparisons    │
│ • Reasoning      │
└──────────────────┘

┌──────────────────────┐
│SYNTHESIZER AGENT     │
├──────────────────────┤
│ Data Source:         │
│ • Other agents       │
│                      │
│ Use Cases:           │
│ • Combine results    │
│ • Add citations      │
│ • Resolve conflicts  │
│ • Final answer       │
└──────────────────────┘
```

## State Flow Through Workflow

```
Initial State                    After Supervisor              After Agents
┌──────────────┐                ┌──────────────┐              ┌──────────────┐
│ question     │───────────────>│ question     │─────────────>│ question     │
│ session_id   │                │ session_id   │              │ session_id   │
│ messages     │                │ messages     │              │ messages     │
│              │                │ agents_needed│              │ agents_needed│
│              │                │ exec_strategy│              │ exec_strategy│
│              │                │              │              │ sql_results  │
│              │                │              │              │ web_results  │
│              │                │              │              │ agents_used  │
└──────────────┘                └──────────────┘              └──────────────┘
                                                                      │
                                                                      ▼
                                                              After Synthesizer
                                                              ┌──────────────┐
                                                              │ question     │
                                                              │ session_id   │
                                                              │ messages     │
                                                              │ agents_needed│
                                                              │ exec_strategy│
                                                              │ sql_results  │
                                                              │ web_results  │
                                                              │ agents_used  │
                                                              │ final_answer │
                                                              │ citations    │
                                                              └──────────────┘
```

## Technology Stack

```
┌─────────────────────────────────────────────────────────────┐
│                      Application Layer                      │
│                                                             │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────┐      │
│  │   FastAPI    │  │  LangGraph    │  │   Pydantic   │      │
│  │  (REST API)  │  │(Orchestration)│  │ (Validation) │      │
│  └──────────────┘  └───────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        Agent Layer                          │
│                                                             │
│  ┌────┐  ┌────┐  ┌────┐  ┌────┐  ┌────┐                     │
│  │RAG │  │SQL │  │Web │  │Rea │  │Syn │                     │
│  └────┘  └────┘  └────┘  └────┘  └────┘                     │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       API Client Layer                      │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  LLM Client  │  │Embedding Cli │  │ Search Client│       │
│  │(OpenAI/Anth) │  │   (OpenAI)   │  │   (Tavily)   │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      Storage Layer                          │
│                                                             │
│  ┌──────────────┐  ┌──────────────┐                         │
│  │  PostgreSQL  │  │   pgvector   │                         │
│  │  (Database)  │  │(Vector Store)│                         │
│  └──────────────┘  └──────────────┘                         │
└─────────────────────────────────────────────────────────────┘
```

## Request/Response Flow

```
1. User sends query via REST API
   ↓
2. FastAPI validates request and creates session
   ↓
3. LangGraph workflow starts
   ↓
4. Supervisor analyzes query and selects agents
   ↓
5. Selected agents execute in parallel/sequential
   ↓
   ├─> RAG Agent: Searches vector database
   ├─> SQL Agent: Generates and executes SQL
   ├─> Web Search: Searches internet
   └─> Reasoning: Analyzes with LLM
   ↓
6. Synthesizer combines all results
   ↓
7. Output node formats final response
   ↓
8. FastAPI returns response to user
```

## Key Design Patterns

1. **Strategy Pattern**: Different agents for different data sources
2. **Chain of Responsibility**: Supervisor routes to appropriate agents
3. **Composite Pattern**: Synthesizer combines multiple agent results
4. **Factory Pattern**: Agent creation and initialization
5. **Singleton Pattern**: Settings and configuration management
6. **Decorator Pattern**: Retry logic and error handling

## Scalability Considerations

```
Current Architecture (Single Instance)
┌──────────────┐
│   FastAPI    │
│   Instance   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  PostgreSQL  │
│   + pgvector │
└──────────────┘

Future Architecture (Scaled)
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   FastAPI    │  │   FastAPI    │  │   FastAPI    │
│  Instance 1  │  │  Instance 2  │  │  Instance N  │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └─────────────────┴─────────────────┘
                         │
                         ▼
              ┌──────────────────┐
              │  Load Balancer   │
              └──────────────────┘
                         │
       ┌─────────────────┼─────────────────┐
       ▼                 ▼                 ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│     Redis    │  │  PostgreSQL  │  │   pgvector   │
│  (Sessions)  │  │  (Database)  │  │(Vector Store)│
└──────────────┘  └──────────────┘  └──────────────┘
```

This architecture diagram provides a visual overview of how all components work together!
