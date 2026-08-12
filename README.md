# MealMind

**MealMind** is an agentic AI meal-planning system that creates personalized meal recommendations based on user preferences, dietary restrictions, conversation context, and previously planned meals.

It combines **RAG, CAG, memory, tool calling, and multi-agent orchestration** to build a personalized meal-planning experience. The system can retrieve recipes from a Qdrant vector database, search for new recipes when requested, learn user preferences from conversations, and regenerate recommendations when a candidate violates an allergy, dislike, or repetition constraint.

## Architecture

```text
                         ┌──────────────┐
                         │     User     │
                         └──────┬───────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │    FastAPI      │
                       │   Chat API      │
                       └────────┬────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   LangGraph     │
                       │   Orchestrator  │
                       └────────┬────────┘
                                │
                    ┌───────────┼────────────┐
                    │           │            │
                    ▼           ▼            ▼
              Meal Type     CAG / Memory   Request
              Classifier      Context       Router
                                               │
                           ┌───────────────────┼──────────────────┐
                           │                   │                  │
                           ▼                   ▼                  ▼
                       Exact SQL             RAG              Web Search
                       Recipe Search       Qdrant              Tool
                           │                   │                  │
                           └───────────────────┼──────────────────┘
                                               ▼
                                      ┌─────────────────┐
                                      │  Meal Planner   │
                                      │      Agent      │
                                      └────────┬────────┘
                                               │
                              ┌────────────────┼────────────────┐
                              │                │                │
                              ▼                ▼                ▼
                         Allergy          Dislike          History
                         Validator        Validator        Validator
                              │                │                │
                              └────────────────┼────────────────┘
                                               ▼
                                      ┌─────────────────┐
                                      │ Final Validator │
                                      └────────┬────────┘
                                               │
                              ┌────────────────┴──────────────┐
                              │                               │
                         Valid meal                    Invalid meal
                              │                               │
                              ▼                               │
                       Persist meal                           │            
                              │                               │            
                              ▼                               │            
                          Response                            │            
                                                              │            
                                                              └──----------► Regenerate
```

### Regeneration Loop

A generated recommendation is validated before it is returned to the user.

If the meal:

- contains an allergen,
- violates a hard dietary restriction,
- contains a disliked ingredient when suitable alternatives exist, or
- was recently planned,

the candidate is rejected and the graph routes back to the meal-planning stage to generate or retrieve another candidate.

The loop is bounded by a configurable maximum number of attempts to prevent infinite agent execution.

---

## Core Features

### Personalized Meal Planning

Users can request meals naturally:

```text
I want something with chicken and mushrooms for dinner.
```

The system identifies the meal type, ingredients, and criteria and retrieves suitable recipes.

### RAG with Qdrant

Recipes are embedded and stored in **Qdrant**.

The searchable representation contains information such as:

- recipe name
- ingredients
- meal types
- cuisine
- dietary criteria
- description

Semantic search is used for descriptive requests, while exact SQL queries are used when the user provides a specific recipe name.

### Context-Augmented Generation (CAG)

Important user information is loaded directly into the agent context:

```text
Allergies
Dislikes
Likes
Recent meals
```

This information is treated as deterministic application context rather than relying on semantic retrieval.

### Short-Term Memory

The current conversation is maintained through LangGraph state/checkpointing so the assistant can understand follow-up requests.

### Long-Term Memory

The system extracts and stores durable information such as:

```text
"I love soup."       → LIKE: soup
"I don't like olives." → DISLIKE: olives
"I'm allergic to peanuts." → ALLERGY: peanuts
```

The memory extractor is conservative and does not treat every request as a permanent preference.

### Tool Calling

The agents can use controlled tools for:

- recipe search
- semantic retrieval
- user context
- meal history
- memory persistence
- web recipe search

### Multi-Agent Workflow

Specialized components handle different responsibilities:

- **Meal Planner Agent** — selects or generates suitable meal candidates
- **Memory Agent** — extracts long-term preferences from conversation
- **Allergy Validator** — checks hard dietary restrictions
- **Dislike Validator** — evaluates disliked ingredients
- **History Validator** — prevents repetitive recommendations
- **Response Agent** — produces the final user-facing response

Independent validation tasks can run in parallel.

### Safety and Deterministic Validation

The LLM is not trusted to enforce critical business rules.

Allergy checks, repetition checks, database writes, and final candidate validation are handled by deterministic application logic.

The system follows:

> **LLM for reasoning, code for rules.**

### Web Search

When the user explicitly asks for a new recipe or a recipe that is not available in the knowledge base, the system can use a web-search tool and normalize the result before it enters the recommendation pipeline.

---

## Technology Stack

### AI & Orchestration

- Python
- LangChain
- LangGraph
- Ollama
- Qwen3
- Structured LLM outputs
- Tool calling

### RAG & Data

- Qdrant — vector database
- PostgreSQL — application data and user memory
- SQLAlchemy
- Alembic
- Dedicated embedding model

### API & Backend

- FastAPI
- Pydantic
- AsyncIO
- Async database access

### Infrastructure

- Docker
- Docker Compose
- `uv`

### Testing & Quality

- pytest
- pytest-asyncio
- Unit tests
- Integration tests
- Graph/workflow tests
- RAG evaluation

---

## Data Flow

```text
User Message
     │
     ▼
Request Understanding
     │
     ├── Meal Type
     ├── Ingredients
     ├── Criteria
     └── Recipe Name / Intent
     │
     ▼
Load User Context
     │
     ├── Allergies
     ├── Dislikes
     ├── Likes
     └── Recent Meals
     │
     ▼
Route Request
     │
     ├── Exact Recipe → PostgreSQL
     ├── Description  → Qdrant RAG
     ├── New Recipe   → Web Search
     └── No Criteria  → Random Candidate
     │
     ▼
Meal Planner
     │
     ▼
Parallel Validation
     │
     ├── Allergy
     ├── Dislike
     └── History
     │
     ▼
Final Validation
     │
     ├── Valid   → Persist + Respond
     │
     └── Invalid → Regenerate
```

---

## Project Structure

```text
meal-mind/
├── app/
│   ├── agents/
│   ├── api/
│   ├── db/
│   ├── graph/
│   ├── harness/
│   ├── memory/
│   ├── rag/
│   ├── tools/
│   └── llm/
│
├── data/
│   └── recipes.json
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── graph/
│
├── scripts/
│   └── ingest_recipes.py
│
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

---

## Running the Project

### Prerequisites

- Docker
- Docker Compose
- `uv`

### Start Services

```bash
docker compose up -d
```

Pull the local models:

```bash
docker compose exec ollama ollama pull qwen3:8b
docker compose exec ollama ollama pull qwen3-embedding
```

Run database migrations and ingest recipes:

```bash
uv run alembic upgrade head
uv run python scripts/ingest_recipes.py
```

Start the API:

```bash
uv run uvicorn app.main:app --reload
```

The API will be available at:

```text
http://localhost:8000
```

---

## Example

```text
User:
I am allergic to peanuts and I don't like olives.

User:
I want a quick dinner with chicken and mushrooms.

MealMind:
→ identifies dinner
→ loads allergy/dislike context
→ searches Qdrant
→ selects candidate recipes
→ validates candidates in parallel
→ rejects unsafe/repetitive candidates
→ regenerates if necessary
→ returns a validated meal
→ stores the planned meal
```

On future conversations, the system can use the stored preferences and meal history to provide increasingly personalized recommendations.

---

## Design Principles

- **LLM for reasoning, deterministic code for business rules**
- **Semantic search for meaning, SQL for exact data**
- **Memory should be explicit and controlled**
- **Agents should have focused responsibilities**
- **LangGraph controls the workflow**
- **Critical constraints must be enforced outside the LLM**
- **All important LLM outputs should be structured and validated**
- **Agent loops must always be bounded**
- **Async I/O should be used for independent external operations**
- **Observability and evaluation are part of the architecture**

---

## Future Extensions

Potential extensions include:

- Hybrid Qdrant retrieval and reranking
- Semantic long-term memory
- Personalized recipe ranking
- Feedback-based recommendation learning
- MCP-based tools
- LangSmith/OpenTelemetry tracing
- Agent evaluation and benchmarking
- Nutrition-aware recommendations
- Weekly meal planning
- Shopping-list generation
- Multi-user and household preferences
