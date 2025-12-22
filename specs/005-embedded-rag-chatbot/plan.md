# Implementation Plan: Integrated RAG Chatbot Embedded in Published Book

**Branch**: `005-embedded-rag-chatbot` | **Date**: 2025-12-20 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-embedded-rag-chatbot/spec.md`

## Summary

Build a Retrieval-Augmented Generation (RAG) chatbot that answers questions strictly based on the book content in the existing Docusaurus documentation. The system supports two modes: Full Book Mode (semantic search across all content) and Selected Text Only Mode (answers grounded exclusively in user-selected text). The implementation uses OpenAI Agents for answer generation, FastAPI for backend API, Qdrant Cloud for vector storage, and Neon Serverless Postgres for chat history persistence.

**Primary Requirements**:
- Ingest and chunk book content from `docs/` directory into Qdrant
- Retrieve relevant chunks using semantic search (Full Book Mode)
- Answer questions using only selected text (Selected Text Only Mode)
- Generate grounded answers with source citations using OpenAI Agents
- Persist chat history and sessions in Neon Postgres
- Embed chatbot UI in existing Docusaurus interface

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript/React (frontend - Docusaurus)
**Primary Dependencies**:
- Backend: FastAPI, OpenAI Python SDK, Qdrant Client, asyncpg/psycopg3
- Frontend: Docusaurus (existing), React chat UI components
**Storage**:
- Vector: Qdrant Cloud Free Tier (embeddings, metadata)
- Relational: Neon Serverless Postgres (chat sessions, messages)
**Testing**: pytest (backend), Jest/React Testing Library (frontend), integration tests via httpx
**Target Platform**:
- Backend: Linux server (Render/Railway/Fly.io)
- Frontend: Docusaurus static site with client-side interactions
**Project Type**: Web application (backend API + frontend integration)
**Performance Goals**:
- Answer generation: <3s p95 latency
- Concurrent users: 50+ without degradation
- Ingestion: Complete docs/ in <10 minutes
**Constraints**:
- OpenAI API rate limits
- Qdrant Cloud Free Tier: 1GB storage, 1 collection
- Session-based auth, 30 req/min rate limiting per session
**Scale/Scope**:
- Book content: ~100-500 markdown files
- Expected users: 100 concurrent peak
- Chat history: Indefinite retention

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Note**: Constitution file contains only template placeholders. Using general best practices for this check:

- ✅ **Modularity**: Backend separated into services (ingestion, retrieval, chat), frontend as Docusaurus plugin
- ✅ **Testability**: Each component (chunker, embedder, retriever, agent) independently testable
- ✅ **Simplicity**: Direct integration patterns, no over-engineering (no caching layer, no queue system for MVP)
- ✅ **Clear Contracts**: OpenAPI spec for all endpoints, typed Pydantic models
- ⚠️ **External Dependencies**: 3 external services (OpenAI, Qdrant, Neon) - acceptable for spec requirements
- ✅ **Error Handling**: Graceful degradation defined for each external service failure
- ✅ **Observability**: Structured logging, clear error messages, HTTP status codes

**Re-evaluation needed after Phase 1**: Verify data model and API contracts maintain simplicity and testability.

## High-Level Architecture

```text
┌─────────────────────────────────────────────────────────────────────┐
│                         User Browser                                 │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │          Docusaurus Book UI                                 │    │
│  │  ┌──────────────┐  ┌───────────────────────────────┐       │    │
│  │  │ Book Content │  │   Chatbot Widget (React)      │       │    │
│  │  │  (Markdown)  │  │  - Mode Toggle (Full/Selected)│       │    │
│  │  │              │  │  - Text Selection Handler     │       │    │
│  │  │              │  │  - Chat Interface             │       │    │
│  │  └──────────────┘  └───────────────────────────────┘       │    │
│  └────────────────────────────────────────────────────────────┘    │
│                              │                                       │
│                              │ HTTP/REST (session tokens)            │
│                              ▼                                       │
└──────────────────────────────┼───────────────────────────────────────┘
                               │
┌──────────────────────────────┼───────────────────────────────────────┐
│                    FastAPI Backend                                   │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │                      API Layer                              │    │
│  │  - POST /chat (question, mode, selected_text, session_id)  │    │
│  │  - GET /chat/history/{session_id}                          │    │
│  │  - POST /chat/session (create new session)                 │    │
│  │  - POST /ingest (admin: re-ingest docs)                    │    │
│  │  - Middleware: Auth, Rate Limiting, Error Handling         │    │
│  └────────────────────────────────────────────────────────────┘    │
│                              │                                       │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │                   Service Layer                             │    │
│  │  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐  │    │
│  │  │   Ingestion  │  │   Retrieval  │  │   Chat Agent    │  │    │
│  │  │   Service    │  │   Service    │  │   Service       │  │    │
│  │  │              │  │              │  │                 │  │    │
│  │  │ - Load docs/ │  │ - Query      │  │ - OpenAI Agent │  │    │
│  │  │ - Chunk text │  │   Qdrant     │  │ - Context      │  │    │
│  │  │ - Embed      │  │ - Format     │  │   grounding    │  │    │
│  │  │ - Store      │  │   citations  │  │ - Citation     │  │    │
│  │  │   Qdrant     │  │              │  │   generation   │  │    │
│  │  └──────────────┘  └──────────────┘  └─────────────────┘  │    │
│  └────────────────────────────────────────────────────────────┘    │
│                              │                                       │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │                   Data Access Layer                         │    │
│  │  ┌──────────────┐  ┌──────────────┐                        │    │
│  │  │   Qdrant     │  │   Postgres   │                        │    │
│  │  │   Client     │  │   Client     │                        │    │
│  │  └──────────────┘  └──────────────┘                        │    │
│  └────────────────────────────────────────────────────────────┘    │
└──────────────────────────────┼───────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
        ▼                      ▼                      ▼
┌───────────────┐    ┌──────────────────┐    ┌────────────────┐
│   OpenAI API  │    │  Qdrant Cloud    │    │ Neon Postgres  │
│               │    │                  │    │                │
│ - Embeddings  │    │ - Vector search  │    │ - Sessions     │
│ - Agent Chat  │    │ - Chunks storage │    │ - Messages     │
└───────────────┘    └──────────────────┘    └────────────────┘
```

**Architecture Rationale**:
1. **Separation of Concerns**: Frontend handles UI/UX, backend handles business logic and external service orchestration
2. **Service Layer Pattern**: Clear separation between ingestion, retrieval, and chat agent responsibilities
3. **Stateless API**: Session state stored in Postgres, not in-memory (enables horizontal scaling)
4. **Mode Toggle Logic**: Controlled at service layer - retrieval service bypassed in Selected Text Only Mode

## Project Structure

### Documentation (this feature)

```text
specs/005-embedded-rag-chatbot/
├── spec.md              # Feature specification
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (technology choices, best practices)
├── data-model.md        # Phase 1 output (entities, schemas)
├── quickstart.md        # Phase 1 output (setup instructions)
├── contracts/           # Phase 1 output (API schemas)
│   └── openapi.yaml     # FastAPI endpoint specifications
├── checklists/          # Quality validation
│   └── requirements.md  # Spec validation checklist (complete)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # Environment config (OpenAI, Qdrant, Neon)
│   ├── models/                    # Pydantic models
│   │   ├── chat.py                # ChatMessage, ChatSession
│   │   ├── book.py                # BookChunk, ChunkMetadata
│   │   └── api.py                 # Request/Response models
│   ├── services/                  # Business logic
│   │   ├── ingestion.py           # Load, chunk, embed, store docs
│   │   ├── retrieval.py           # Semantic search in Qdrant
│   │   ├── agent.py               # OpenAI Agent integration
│   │   └── session.py             # Session management
│   ├── api/                       # Route handlers
│   │   ├── chat.py                # Chat endpoints
│   │   ├── session.py             # Session endpoints
│   │   └── admin.py               # Ingestion endpoint
│   ├── db/                        # Database clients
│   │   ├── qdrant_client.py       # Qdrant connection, operations
│   │   ├── postgres_client.py     # Neon Postgres connection
│   │   └── migrations/            # SQL schema migrations
│   │       └── 001_initial.sql    # Create sessions, messages tables
│   ├── middleware/                # FastAPI middleware
│   │   ├── auth.py                # Session-based auth
│   │   ├── rate_limit.py          # Rate limiting (30 req/min/session)
│   │   └── error_handler.py       # Global error handling
│   └── utils/                     # Utilities
│       ├── chunker.py             # Text chunking logic
│       ├── embedder.py            # OpenAI embedding wrapper
│       └── citation_formatter.py  # Format source citations
├── tests/
│   ├── unit/                      # Unit tests
│   │   ├── test_chunker.py
│   │   ├── test_retrieval.py
│   │   └── test_agent.py
│   ├── integration/               # Integration tests
│   │   ├── test_chat_flow.py      # End-to-end chat scenarios
│   │   ├── test_ingestion.py      # Docs → Qdrant flow
│   │   └── test_modes.py          # Full Book vs Selected Text
│   └── fixtures/                  # Test data
│       └── sample_docs/           # Sample markdown files
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment variable template
└── README.md                      # Backend setup instructions

docs/
├── src/
│   ├── components/
│   │   └── ChatWidget/            # React chatbot component
│   │       ├── index.tsx          # Main component
│   │       ├── ChatInterface.tsx  # Message display, input
│   │       ├── ModeToggle.tsx     # Full Book / Selected Text toggle
│   │       ├── SelectionHandler.tsx # Text selection detection
│   │       ├── SessionManager.tsx # Session creation, history
│   │       └── styles.module.css  # Component styles
│   ├── hooks/
│   │   ├── useChat.ts             # Chat API interaction
│   │   ├── useTextSelection.ts    # Text selection state
│   │   └── useSession.ts          # Session management
│   └── services/
│       └── chatApi.ts             # Backend API client
├── docusaurus.config.js           # Add chatbot plugin config
└── package.json                   # Add chat UI dependencies

.env                               # Environment secrets (not committed)
├── OPENAI_API_KEY
├── QDRANT_URL
├── QDRANT_API_KEY
├── NEON_DATABASE_URL
└── SESSION_SECRET_KEY
```

**Structure Decision**: Web application pattern (Option 2) selected because:
- Clear separation between FastAPI backend and Docusaurus frontend
- Backend is standalone service (can be deployed independently)
- Frontend integrates chatbot as React component within existing Docusaurus

## Complexity Tracking

No constitution violations. All complexity is justified by spec requirements:
- External dependencies (OpenAI, Qdrant, Neon) are explicitly required by spec
- Service layer pattern maintains testability and modularity
- No premature abstractions or over-engineering

---

## Phase 0: Research & Technology Decisions

**Purpose**: Resolve all "NEEDS CLARIFICATION" items from Technical Context and establish best practices for each technology choice.

### Research Tasks

1. **OpenAI Agents SDK Integration**
   - Decision needed: Use `openai.agents` API or legacy `ChatCompletion` with tool calling?
   - Best practices for grounding responses to retrieved context
   - Token budget management for context + conversation history

2. **Chunking Strategy**
   - Decision needed: Fixed-size vs semantic chunking?
   - Optimal chunk size for technical documentation (512, 1024, 2048 tokens?)
   - Overlap strategy for maintaining context across chunks

3. **Qdrant Collection Configuration**
   - Vector dimensions for `text-embedding-3-small` (1536 dimensions)
   - Index type (HNSW parameters: m, ef_construct)
   - Payload schema for metadata (file path, section, chapter, page)

4. **Session-Based Authentication**
   - Session token generation (JWT vs UUID?)
   - Storage: In Postgres or separate session store?
   - Expiration policy

5. **Rate Limiting Implementation**
   - Library: slowapi, fastapi-limiter, or custom middleware?
   - Storage backend for rate limit counters (Redis vs in-memory for MVP?)

6. **Docusaurus Plugin Integration**
   - Swizzling vs custom plugin for chatbot widget?
   - How to inject chatbot into all pages without breaking existing layout?

7. **Citation Formatting**
   - Extract section/chapter from markdown frontmatter vs heading hierarchy?
   - Link format: relative paths, absolute URLs, or anchor links?

### Research Outputs (to be documented in research.md)

For each task above, document:
- **Decision**: What was chosen
- **Rationale**: Why chosen (performance, compatibility, simplicity)
- **Alternatives Considered**: What else was evaluated
- **Implementation Notes**: Key configuration details

---

## Phase 1: Data Model & API Contracts

### Data Model (data-model.md)

**Entities**:

1. **ChatSession**
   - `session_id` (UUID, primary key)
   - `created_at` (timestamp)
   - `user_identifier` (string, nullable - for future user association)
   - `last_activity` (timestamp)

2. **ChatMessage**
   - `message_id` (UUID, primary key)
   - `session_id` (UUID, foreign key → ChatSession)
   - `role` (enum: 'user' | 'assistant')
   - `content` (text)
   - `mode` (enum: 'full_book' | 'selected_text')
   - `selected_text` (text, nullable - only for selected_text mode)
   - `citations` (JSON array of {file, section, url}, nullable - only for assistant)
   - `created_at` (timestamp)

3. **BookChunk** (stored in Qdrant, not Postgres)
   - `id` (string, Qdrant point ID)
   - `vector` (float[], 1536 dimensions from text-embedding-3-small)
   - `payload`:
     - `text` (string, original chunk content)
     - `file_path` (string, relative path from docs/)
     - `chapter` (string, extracted from file structure or frontmatter)
     - `section` (string, heading hierarchy)
     - `url_path` (string, Docusaurus URL for this content)

**Relationships**:
- ChatSession ←→ ChatMessage (one-to-many)
- BookChunk has no direct relation (queried via vector similarity)

**Validation Rules**:
- `session_id` must exist when creating ChatMessage
- `selected_text` required when `mode = 'selected_text'`
- `citations` only present on assistant messages
- `mode` must be one of the defined enum values

**State Transitions**:
- Session: created → active (on first message) → inactive (no activity for 24h, for future cleanup)
- Message: immutable once created (append-only log)

### API Contracts (contracts/openapi.yaml)

**Endpoints**:

```yaml
POST /api/v1/chat
  Summary: Send a chat message and get AI response
  Request Body:
    session_id: string (UUID)
    question: string
    mode: 'full_book' | 'selected_text'
    selected_text: string | null (required if mode = 'selected_text')
  Response 200:
    message_id: string (UUID)
    role: 'assistant'
    content: string (answer)
    citations: array of {file: string, section: string, url: string}
    created_at: string (ISO 8601)
  Response 400: Invalid request (missing selected_text, etc.)
  Response 429: Rate limit exceeded
  Response 500: Server error (OpenAI/Qdrant/Neon failure)

POST /api/v1/session
  Summary: Create a new chat session
  Request Body: {} (empty)
  Response 201:
    session_id: string (UUID)
    created_at: string (ISO 8601)

GET /api/v1/chat/history/{session_id}
  Summary: Retrieve chat history for a session
  Parameters:
    session_id: path parameter (UUID)
    limit: query parameter (int, default 50, max 200)
    offset: query parameter (int, default 0)
  Response 200:
    messages: array of ChatMessage objects
    total_count: int
  Response 404: Session not found

POST /api/v1/admin/ingest
  Summary: Trigger book content ingestion (admin only)
  Request Body:
    force_reindex: boolean (default false)
  Response 202: Ingestion started
    task_id: string (for future polling)
  Response 403: Unauthorized

GET /api/v1/health
  Summary: Health check
  Response 200:
    status: 'healthy'
    dependencies:
      openai: 'connected' | 'error'
      qdrant: 'connected' | 'error'
      postgres: 'connected' | 'error'
```

**Error Response Schema**:
```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "You have exceeded 30 requests per minute. Please try again later.",
    "details": {}
  }
}
```

### Quickstart (quickstart.md)

**Setup Instructions**:

1. **Prerequisites**:
   - Python 3.11+
   - Node.js 18+ (for Docusaurus)
   - OpenAI API key
   - Qdrant Cloud account (free tier)
   - Neon Postgres database

2. **Backend Setup**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env with your API keys
   python src/main.py  # Runs on http://localhost:8000
   ```

3. **Initial Ingestion**:
   ```bash
   curl -X POST http://localhost:8000/api/v1/admin/ingest
   # Wait for ingestion to complete (~5-10 minutes)
   ```

4. **Frontend Setup**:
   ```bash
   cd docs
   npm install
   npm run start  # Runs on http://localhost:3000
   ```

5. **Verify Integration**:
   - Open http://localhost:3000
   - Look for chatbot widget in bottom-right corner
   - Ask a question about book content
   - Verify answer with citations

### Agent Context Update

*(Will run `.specify/scripts/powershell/update-agent-context.ps1 -AgentType claude` after this plan is complete)*

---

## Ingestion Pipeline Design

### Overview

The ingestion pipeline reads all markdown files from `docs/`, chunks them semantically, generates embeddings, and stores them in Qdrant with rich metadata for citation generation.

### Detailed Flow

```text
┌─────────────┐
│  docs/      │
│  (Markdown  │
│   files)    │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────┐
│ 1. Document Loader                │
│  - Walk docs/ directory           │
│  - Filter: *.md, *.mdx            │
│  - Exclude: node_modules, build   │
│  - Read file contents              │
│  - Extract frontmatter (title,    │
│    sidebar_label, slug)           │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 2. Metadata Extractor             │
│  - File path → URL path           │
│  - Heading hierarchy → sections   │
│  - Frontmatter → chapter/title    │
│  - Code blocks → preserve inline  │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 3. Semantic Chunker               │
│  - Strategy: Sentence-based with  │
│    512 token target, 50 overlap   │
│  - Preserve: Code blocks intact   │
│  - Preserve: Heading context      │
│  - Output: Chunks with metadata   │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 4. Embedding Generator            │
│  - Model: text-embedding-3-small  │
│  - Batch: 100 chunks at a time    │
│  - Rate limit: Respect OpenAI API │
│  - Output: 1536-dim vectors       │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 5. Qdrant Uploader                │
│  - Collection: book_content       │
│  - Upsert: Batch 100 points       │
│  - Payload: text, file_path,      │
│    chapter, section, url_path     │
│  - Index: HNSW (m=16, ef=100)     │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ Qdrant Cloud (book_content)      │
│  - Vectors: ~1000-5000 chunks     │
│  - Payload indexed for filtering  │
└──────────────────────────────────┘
```

### Chunking Strategy Details

**Algorithm**: Sentence-based semantic chunking
- Start with paragraph boundaries
- Split on sentence endings (., !, ?)
- Target chunk size: 512 tokens (±10%)
- Overlap: 50 tokens (last 50 tokens of chunk N = first 50 of chunk N+1)
- Special handling:
  - Code blocks: Never split, include entire block in chunk
  - Lists: Keep list items together when possible
  - Tables: Keep entire table in one chunk
  - Headings: Prepend heading context to each chunk from that section

**Rationale**:
- 512 tokens balances context richness with retrieval precision
- Sentence boundaries preserve semantic coherence
- Overlap ensures no information lost at chunk boundaries
- Code block preservation critical for technical documentation

### Metadata Schema

Each chunk stored in Qdrant has payload:

```json
{
  "text": "The actual chunk content with code blocks preserved...",
  "file_path": "docs/module-1-ros2/introduction.md",
  "chapter": "Module 1: ROS2 Fundamentals",
  "section": "Introduction > Getting Started",
  "url_path": "/module-1-ros2/introduction#getting-started",
  "doc_type": "tutorial",
  "tags": ["ros2", "beginner"],
  "heading_level": 2
}
```

**Metadata Extraction**:
- `file_path`: Relative path from repository root
- `chapter`: From frontmatter `title` or first H1
- `section`: Heading hierarchy (H1 > H2 > H3)
- `url_path`: Docusaurus slug + heading anchor
- `doc_type`: Inferred from file path or frontmatter
- `tags`: From frontmatter `tags` array

---

## Retrieval Pipeline Design

### Full Book Mode Flow

```text
User Question
     │
     ▼
┌──────────────────────────────────┐
│ 1. Query Embedding                │
│  - Embed question with            │
│    text-embedding-3-small         │
│  - Output: 1536-dim vector        │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 2. Qdrant Semantic Search         │
│  - Query vector against           │
│    book_content collection        │
│  - Top-k: 5 chunks                │
│  - Similarity: Cosine             │
│  - Score threshold: 0.7           │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 3. Citation Formatter             │
│  - Extract metadata from payloads │
│  - Format:                        │
│    {                              │
│      file: "Module 1 > Intro",    │
│      section: "Getting Started",  │
│      url: "/module-1/intro#..."   │
│    }                              │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│ 4. Context Assembly               │
│  - Concatenate top-k chunk texts  │
│  - Deduplicate if same section    │
│  - Format for agent prompt        │
└──────┬───────────────────────────┘
       │
       ▼
  To OpenAI Agent
```

### Selected Text Only Mode Flow

```text
User Question + Selected Text
     │
     │ (NO embedding, NO Qdrant query)
     │
     ▼
┌──────────────────────────────────┐
│ Context Assembly                  │
│  - Use selected_text directly     │
│  - No retrieval, no augmentation  │
│  - Strict isolation enforcement   │
└──────┬───────────────────────────┘
       │
       ▼
  To OpenAI Agent
```

**Key Difference**: Selected Text Only Mode **completely bypasses** the retrieval pipeline. The context is the selected text verbatim, with no additional chunks retrieved.

### Metadata Handling for Citations

**Citation Generation Logic**:
1. For each retrieved chunk, extract payload metadata
2. Format readable citation:
   - **File**: Human-readable chapter name (from `chapter` field)
   - **Section**: Heading hierarchy (from `section` field)
   - **URL**: Full Docusaurus link (from `url_path` field)
3. Deduplicate citations from same section
4. Sort citations by relevance score (highest first)
5. Include in agent context and response

**Example Citation Output**:
```json
[
  {
    "file": "Module 1: ROS2 Fundamentals",
    "section": "Introduction > Getting Started",
    "url": "https://yourbook.com/module-1-ros2/introduction#getting-started"
  },
  {
    "file": "Module 2: Simulation",
    "section": "Gazebo Setup",
    "url": "https://yourbook.com/module-2-simulation/gazebo#setup"
  }
]
```

---

## OpenAI Agent Design

### Agent Responsibilities

1. **Context Grounding**: Generate answers strictly from provided context
2. **Citation Integration**: Reference sources naturally in response
3. **Hallucination Prevention**: Refuse to answer when context insufficient
4. **Markdown Formatting**: Preserve code blocks, lists, emphasis

### Tool Usage

**Tools Provided to Agent**:
- **None for MVP** - Agent operates in pure chat mode with system instructions
- Future: Could add tools for calculations, code execution, etc.

**Rationale**: Spec requires answers grounded in book content only. No tool calling needed for simple Q&A. OpenAI Agent's text generation is sufficient.

### Prompt Grounding Rules

**System Prompt Template**:

```text
You are a helpful assistant that answers questions about a technical book.

CRITICAL RULES:
1. Answer ONLY based on the provided context below. Do not use external knowledge.
2. If the context does not contain enough information to answer the question, respond with: "I don't have information about that in the book."
3. Include citations to sources in your answer. Reference the section/chapter where information was found.
4. Preserve technical formatting: code blocks, command syntax, file paths.
5. Be concise but complete. Aim for 2-4 paragraphs unless more detail is needed.

MODE: {mode}
{mode_instructions}

CONTEXT:
{context}

{citations_formatted}
```

**Mode-Specific Instructions**:

- **Full Book Mode**:
  ```
  You have access to relevant sections from the entire book. Synthesize information from multiple sources if needed.
  ```

- **Selected Text Only Mode**:
  ```
  You have access ONLY to the text the user selected. Do not reference or infer anything beyond this selection.
  If the question cannot be answered from this selection alone, say: "I cannot answer that based on the selected text."
  ```

**Context Formatting**:
```text
--- Section 1: {chapter} > {section} ---
{chunk_text}

--- Section 2: {chapter} > {section} ---
{chunk_text}

...
```

**Citations Formatting**:
```text
SOURCES:
- Module 1: ROS2 Fundamentals > Introduction > Getting Started
- Module 2: Simulation > Gazebo Setup

When referencing these sources in your answer, use natural language like:
"According to the ROS2 Fundamentals introduction, ..."
"As explained in the Gazebo Setup section, ..."
```

### Error Handling in Agent

**Scenarios**:

1. **OpenAI API Failure**:
   - Catch exception, log error
   - Return user-friendly message: "The AI service is temporarily unavailable. Please try again."
   - HTTP 503 Service Unavailable

2. **Context Too Large**:
   - If context exceeds token limit (e.g., >6000 tokens for GPT-4), truncate retrieved chunks
   - Prioritize highest-scoring chunks
   - Log warning for monitoring

3. **Rate Limit from OpenAI**:
   - Catch rate limit exception
   - Return: "The service is experiencing high load. Please try again in a moment."
   - HTTP 429 Too Many Requests

---

## FastAPI Endpoint Design

### Endpoint Specifications

#### POST /api/v1/chat

**Purpose**: Send chat message, get AI-generated response

**Request**:
```json
{
  "session_id": "uuid",
  "question": "How do I install ROS2?",
  "mode": "full_book",
  "selected_text": null
}
```

**Response (200 OK)**:
```json
{
  "message_id": "uuid",
  "role": "assistant",
  "content": "To install ROS2, follow these steps...",
  "citations": [
    {
      "file": "Module 1: ROS2 Fundamentals",
      "section": "Installation",
      "url": "/module-1-ros2/installation"
    }
  ],
  "created_at": "2025-12-20T12:00:00Z"
}
```

**Flow**:
1. Validate request (session exists, mode valid, selected_text if needed)
2. Check rate limit for session (30 req/min)
3. Save user message to Postgres
4. If mode = full_book: Call retrieval service
5. If mode = selected_text: Use selected_text as context
6. Call agent service with context
7. Format citations from retrieval
8. Save assistant message to Postgres
9. Return response

#### POST /api/v1/session

**Purpose**: Create new chat session

**Request**: `{}`

**Response (201 Created)**:
```json
{
  "session_id": "uuid",
  "created_at": "2025-12-20T12:00:00Z"
}
```

**Flow**:
1. Generate new UUID
2. Insert into Postgres sessions table
3. Return session_id

#### GET /api/v1/chat/history/{session_id}

**Purpose**: Retrieve chat history

**Query Params**:
- `limit`: int (default 50, max 200)
- `offset`: int (default 0)

**Response (200 OK)**:
```json
{
  "messages": [
    {
      "message_id": "uuid",
      "role": "user",
      "content": "How do I install ROS2?",
      "mode": "full_book",
      "created_at": "2025-12-20T12:00:00Z"
    },
    {
      "message_id": "uuid",
      "role": "assistant",
      "content": "To install ROS2...",
      "citations": [...],
      "created_at": "2025-12-20T12:00:01Z"
    }
  ],
  "total_count": 42
}
```

**Flow**:
1. Validate session exists
2. Query messages from Postgres with limit/offset
3. Return paginated results

#### POST /api/v1/admin/ingest

**Purpose**: Trigger book content ingestion

**Request**:
```json
{
  "force_reindex": false
}
```

**Response (202 Accepted)**:
```json
{
  "task_id": "uuid",
  "status": "started"
}
```

**Flow**:
1. (Optional) Check admin auth token
2. Call ingestion service asynchronously
3. Return task_id for future polling (optional for MVP)

### Middleware

#### Authentication Middleware

**Purpose**: Validate session tokens

**Logic**:
1. Extract session_id from request body or header
2. Query Postgres to verify session exists
3. If not found: HTTP 401 Unauthorized
4. If found: Attach session to request context, continue

#### Rate Limiting Middleware

**Purpose**: Enforce 30 req/min per session

**Logic**:
1. Use library: `slowapi` or custom implementation
2. Key: session_id
3. Limit: 30 requests per 60 seconds
4. Storage: In-memory dict for MVP (Redis for production)
5. If exceeded: HTTP 429 Too Many Requests

#### Error Handler Middleware

**Purpose**: Catch all exceptions, return consistent error format

**Logic**:
```python
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    if isinstance(exc, ValidationError):
        return JSONResponse(
            status_code=400,
            content={"error": {"code": "VALIDATION_ERROR", "message": str(exc)}}
        )
    elif isinstance(exc, RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={"error": {"code": "RATE_LIMIT_EXCEEDED", "message": "..."}}
        )
    else:
        logger.error(f"Unhandled exception: {exc}")
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": "An error occurred"}}
        )
```

---

## Neon Postgres Usage

### Database Schema

**Table: chat_sessions**

```sql
CREATE TABLE chat_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    user_identifier VARCHAR(255) NULL,  -- For future user association
    INDEX idx_created_at (created_at),
    INDEX idx_last_activity (last_activity)
);
```

**Table: chat_messages**

```sql
CREATE TABLE chat_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    mode VARCHAR(20) NOT NULL CHECK (mode IN ('full_book', 'selected_text')),
    selected_text TEXT NULL,
    citations JSONB NULL,  -- Array of {file, section, url}
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    INDEX idx_session_id (session_id),
    INDEX idx_created_at (created_at)
);
```

### Migration Strategy

**Migration File**: `backend/src/db/migrations/001_initial.sql`

```sql
-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create tables (as above)

-- Seed data (optional)
-- INSERT INTO chat_sessions (session_id) VALUES ('00000000-0000-0000-0000-000000000000');
```

**Execution**: Run manually via `psql` or use Alembic for version control (future enhancement)

### Connection Management

**Library**: `asyncpg` (async PostgreSQL driver)

**Connection Pool**:
```python
# In db/postgres_client.py
import asyncpg

pool = await asyncpg.create_pool(
    dsn=os.getenv("NEON_DATABASE_URL"),
    min_size=5,
    max_size=20,
    command_timeout=60
)
```

**Usage Pattern**:
```python
async with pool.acquire() as conn:
    result = await conn.fetch("SELECT * FROM chat_messages WHERE session_id = $1", session_id)
```

### Stored Data

**What's Stored**:
- All chat sessions (indefinite retention)
- All chat messages (user questions + assistant answers)
- Citations as JSONB (queryable for analytics)
- Selected text when in Selected Text Only Mode

**What's NOT Stored**:
- Retrieved book chunks (those live only in Qdrant)
- Intermediate embeddings or vectors
- Session tokens (generated per request, not persisted)

---

## Validation & Testing Strategy

### Acceptance Criteria Mapping

Based on spec Success Criteria (SC-001 to SC-012):

**SC-001: Response time <3s p95**
- **Test**: Load test with k6 or locust, measure p95 latency
- **Validation**: Run 100 questions, verify 95th percentile <3s

**SC-002: No hallucinations (90% accuracy)**
- **Test**: Curate 100 test questions with known answers from book
- **Validation**: Manual review of responses, score accuracy
- **Metric**: ≥90% correct answers, 0% answers with fabricated information

**SC-003: Citation accuracy (95%)**
- **Test**: For each answer with citations, verify links and sections exist
- **Validation**: Automated link checker + manual spot checks
- **Metric**: ≥95% of citations are valid and relevant

**SC-004: 50 concurrent users**
- **Test**: Load test with 50 concurrent sessions asking questions
- **Validation**: No errors, response times remain <3s

**SC-005: Mode switching (100% correct behavior)**
- **Test**: Integration test switching between modes in same session
- **Validation**:
  - Full Book Mode retrieves from Qdrant
  - Selected Text Only Mode uses only selected_text
  - No cross-contamination

**SC-006: Selected Text isolation (100%)**
- **Test**: Ask question answerable from book but not from selected text
- **Validation**: Response must be "I cannot answer that based on the selected text."
- **Metric**: 0% retrieval beyond selected text

**SC-007: Chat history persistence**
- **Test**: Create session, send messages, close browser, reopen
- **Validation**: All messages retrievable via /chat/history

**SC-008: Ingestion <10 minutes**
- **Test**: Time full ingestion of docs/ directory
- **Validation**: Complete in <10 minutes (monitor with logging)

**SC-009: Coherent synthesis**
- **Test**: User acceptance testing with 10 complex multi-source questions
- **Validation**: Qualitative assessment by domain experts

**SC-010: 99% uptime**
- **Test**: Health check endpoint, external monitoring (future)
- **Validation**: Track downtime over 30 days

**SC-011: Appropriate HTTP status codes**
- **Test**: Unit tests for each error scenario
- **Validation**: 400 for bad input, 429 for rate limit, 500 for server errors, etc.

**SC-012: History retrieval <2s**
- **Test**: Query /chat/history with 200 messages
- **Validation**: Response time <2s

### Testing Pyramid

```text
         /\
        /  \         E2E (5%)
       /____\        - Full user flow: ask question → get answer → verify citation
      /      \       - Browser automation with Playwright
     /  Inte  \
    / gration  \     Integration (25%)
   /____________\    - API tests with real Qdrant/Postgres (test instances)
  /              \   - Chat flow, ingestion flow, mode switching
 /      Unit      \
/________________  \ Unit (70%)
                    - Chunker, embedder, retrieval, agent, citation formatter
                    - Mock external services (OpenAI, Qdrant, Postgres)
                    - Fast, isolated, deterministic
```

### Test Data

**Fixtures**:
- `tests/fixtures/sample_docs/`: 5-10 representative markdown files from docs/
- `tests/fixtures/questions.json`: 50 curated questions with expected citations
- `tests/fixtures/selected_texts.json`: Sample text selections for mode testing

### Continuous Integration

**On Every Commit**:
1. Run unit tests (pytest)
2. Run linting (ruff, mypy)
3. Run integration tests (if Qdrant/Postgres test instances available)

**On PR to Main**:
1. All of the above
2. Load testing (k6 script with 50 concurrent users)
3. Manual QA for acceptance criteria

**On Deploy**:
1. Health check verification
2. Smoke test: Send 1 question, verify response

---

## Phase 1 Completion Checklist

Before proceeding to `/sp.tasks`:

- [ ] research.md created with all technology decisions documented
- [ ] data-model.md created with complete entity schemas
- [ ] contracts/openapi.yaml created with all endpoint specifications
- [ ] quickstart.md created with setup instructions
- [ ] Agent context updated (`.specify/scripts/powershell/update-agent-context.ps1 -AgentType claude` run)
- [ ] Constitution Check re-evaluated (no new violations introduced)

---

## Next Steps

**Command**: `/sp.tasks`

**Purpose**: Break this plan into atomic, testable implementation tasks with:
- Red-Green-Refactor workflow
- Dependency ordering
- Acceptance tests for each task
- Estimated complexity

**Before Running /sp.tasks**:
1. Review this plan for completeness
2. Get stakeholder approval on architecture
3. Ensure all research questions resolved in research.md
4. Verify data model and API contracts align with spec

---

**Plan Status**: Phase 0 and Phase 1 definitions complete. Ready for research and detailed design artifacts.
