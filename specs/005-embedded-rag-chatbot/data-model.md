# Data Model: Integrated RAG Chatbot

**Feature**: 005-embedded-rag-chatbot
**Date**: 2025-12-20
**Purpose**: Define all entities, relationships, validation rules, and state transitions

---

## Entity Definitions

### 1. ChatSession (Postgres)

**Purpose**: Represents a conversation session between a user and the chatbot

**Storage**: Neon Serverless Postgres, `chat_sessions` table

**Schema**:

| Field            | Type                     | Constraints                    | Description                          |
|------------------|--------------------------|--------------------------------|--------------------------------------|
| session_id       | UUID                     | PRIMARY KEY, DEFAULT gen_random_uuid() | Unique session identifier            |
| created_at       | TIMESTAMP WITH TIME ZONE | DEFAULT NOW()                  | Session creation timestamp           |
| last_activity    | TIMESTAMP WITH TIME ZONE | DEFAULT NOW()                  | Last message timestamp (for cleanup) |
| user_identifier  | VARCHAR(255)             | NULL                           | Future: user association             |

**Indexes**:
- `idx_created_at` ON `created_at` (for querying recent sessions)
- `idx_last_activity` ON `last_activity` (for cleanup of inactive sessions)

**Validation Rules**:
- `session_id` must be valid UUIDv4
- `created_at` <= `last_activity` (activity can't precede creation)

**State Transitions**:
```
[Created] → [Active] → [Inactive]
   ↓            ↓           ↓
 NOW()    first message  no activity 24h (future cleanup)
```

**SQL Definition**:
```sql
CREATE TABLE chat_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    user_identifier VARCHAR(255) NULL,
    CONSTRAINT check_activity_after_creation CHECK (last_activity >= created_at)
);

CREATE INDEX idx_created_at ON chat_sessions(created_at);
CREATE INDEX idx_last_activity ON chat_sessions(last_activity);
```

---

### 2. ChatMessage (Postgres)

**Purpose**: Represents a single message (user question or assistant answer) in a chat session

**Storage**: Neon Serverless Postgres, `chat_messages` table

**Schema**:

| Field          | Type                     | Constraints                           | Description                                    |
|----------------|--------------------------|---------------------------------------|------------------------------------------------|
| message_id     | UUID                     | PRIMARY KEY, DEFAULT gen_random_uuid() | Unique message identifier                      |
| session_id     | UUID                     | NOT NULL, FOREIGN KEY → chat_sessions | Parent session                                 |
| role           | VARCHAR(20)              | NOT NULL, CHECK IN ('user', 'assistant') | Message author                                 |
| content        | TEXT                     | NOT NULL                              | Message text (question or answer)              |
| mode           | VARCHAR(20)              | NOT NULL, CHECK IN ('full_book', 'selected_text') | Chat mode when message was sent                |
| selected_text  | TEXT                     | NULL                                  | User-selected text (only for selected_text mode) |
| citations      | JSONB                    | NULL                                  | Source citations (only for assistant messages) |
| created_at     | TIMESTAMP WITH TIME ZONE | DEFAULT NOW()                         | Message timestamp                              |

**Indexes**:
- `idx_session_id` ON `session_id` (for querying session history)
- `idx_created_at` ON `created_at` (for chronological ordering)

**Validation Rules**:
- `session_id` must exist in `chat_sessions` table
- `role` must be 'user' or 'assistant'
- `mode` must be 'full_book' or 'selected_text'
- If `mode = 'selected_text'` AND `role = 'user'`, then `selected_text` must NOT be NULL
- If `role = 'assistant'`, then `citations` should be populated (array of {file, section, url})
- `content` must not be empty string

**State Transitions**:
- Messages are **immutable** once created (append-only log)
- No updates or deletes (except cascade delete when session is deleted)

**SQL Definition**:
```sql
CREATE TABLE chat_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL CHECK (LENGTH(content) > 0),
    mode VARCHAR(20) NOT NULL CHECK (mode IN ('full_book', 'selected_text')),
    selected_text TEXT NULL,
    citations JSONB NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_session_id ON chat_messages(session_id);
CREATE INDEX idx_created_at ON chat_messages(created_at);
```

**Citations JSONB Schema**:
```json
[
  {
    "file": "Module 1: ROS2 Fundamentals",
    "section": "Introduction > Getting Started",
    "url": "/module-1-ros2/introduction#getting-started"
  },
  {
    "file": "Module 2: Simulation",
    "section": "Gazebo Setup",
    "url": "/module-2-simulation/gazebo#setup"
  }
]
```

---

### 3. BookChunk (Qdrant)

**Purpose**: Represents a chunk of book content with its embedding vector

**Storage**: Qdrant Cloud, `book_content` collection

**Schema**:

| Field   | Type      | Description                                           |
|---------|-----------|-------------------------------------------------------|
| id      | string    | Unique chunk identifier (UUID)                        |
| vector  | float[]   | Embedding vector (1536 dimensions, text-embedding-3-small) |
| payload | object    | Metadata (see below)                                  |

**Payload Schema**:

| Field         | Type     | Indexed | Description                                 |
|---------------|----------|---------|---------------------------------------------|
| text          | string   | No      | Original chunk content                      |
| file_path     | string   | Yes     | Relative path from repo root                |
| chapter       | string   | Yes     | Chapter name (from frontmatter or H1)       |
| section       | string   | No      | Heading hierarchy (H1 > H2 > H3)            |
| url_path      | string   | No      | Docusaurus URL for this content             |
| doc_type      | string   | Yes     | Document type (tutorial, reference, guide)  |
| tags          | string[] | No      | Tags from frontmatter                       |
| heading_level | integer  | No      | Heading level (1-6)                         |

**Validation Rules**:
- `vector` must be exactly 1536 dimensions
- `text` must not be empty
- `file_path` must be valid relative path
- `url_path` must start with `/`
- `heading_level` must be 0-6 (0 = no heading)

**Qdrant Collection Config**:
```python
from qdrant_client.models import Distance, VectorParams, PayloadSchemaType

client.create_collection(
    collection_name="book_content",
    vectors_config=VectorParams(
        size=1536,
        distance=Distance.COSINE
    ),
    hnsw_config={
        "m": 16,
        "ef_construct": 100
    }
)

# Create payload indexes for filtering
client.create_payload_index(
    collection_name="book_content",
    field_name="file_path",
    field_schema=PayloadSchemaType.KEYWORD
)
client.create_payload_index(
    collection_name="book_content",
    field_name="chapter",
    field_schema=PayloadSchemaType.KEYWORD
)
client.create_payload_index(
    collection_name="book_content",
    field_name="doc_type",
    field_schema=PayloadSchemaType.KEYWORD
)
```

**Example Point**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "vector": [0.123, -0.456, ...],  // 1536 dimensions
  "payload": {
    "text": "ROS2 (Robot Operating System 2) is a set of software libraries and tools...",
    "file_path": "docs/module-1-ros2/introduction.md",
    "chapter": "Module 1: ROS2 Fundamentals",
    "section": "Introduction > What is ROS2",
    "url_path": "/module-1-ros2/introduction#what-is-ros2",
    "doc_type": "tutorial",
    "tags": ["ros2", "beginner"],
    "heading_level": 2
  }
}
```

---

### 4. RetrievalContext (In-Memory)

**Purpose**: Temporary structure holding retrieved chunks and citations for a single question

**Storage**: In-memory only (not persisted)

**Schema**:

```python
from pydantic import BaseModel

class RetrievalResult(BaseModel):
    chunk_id: str
    score: float  # Cosine similarity score (0-1)
    text: str
    file: str     # From payload.chapter
    section: str  # From payload.section
    url: str      # From payload.url_path

class RetrievalContext(BaseModel):
    question: str
    mode: str  # 'full_book' | 'selected_text'
    results: list[RetrievalResult]  # Top-k retrieved chunks
    selected_text: str | None  # Only for selected_text mode

    def get_context_text(self) -> str:
        """Concatenate all chunk texts for agent prompt"""
        if self.mode == 'selected_text':
            return self.selected_text or ""
        return "\n\n".join([f"--- {r.section} ---\n{r.text}" for r in self.results])

    def get_citations(self) -> list[dict]:
        """Extract unique citations"""
        if self.mode == 'selected_text':
            return []  # No citations for selected text
        citations = []
        seen = set()
        for r in self.results:
            key = (r.file, r.section)
            if key not in seen:
                citations.append({"file": r.file, "section": r.section, "url": r.url})
                seen.add(key)
        return citations
```

**Lifecycle**:
1. Created when user asks question
2. Populated by retrieval service (or selected_text directly)
3. Passed to agent service
4. Citations extracted and saved with assistant message
5. Discarded after request completes

---

## Entity Relationships

### Relationship Diagram

```text
┌─────────────────┐
│  ChatSession    │
│  (Postgres)     │
│                 │
│  - session_id   │
│  - created_at   │
│  - last_activity│
└────────┬────────┘
         │
         │ 1:N
         │
         ▼
┌─────────────────┐
│  ChatMessage    │
│  (Postgres)     │
│                 │
│  - message_id   │
│  - session_id ──┼── FK to ChatSession
│  - role         │
│  - content      │
│  - mode         │
│  - citations    │
└─────────────────┘


┌─────────────────┐
│  BookChunk      │
│  (Qdrant)       │
│                 │
│  - id           │
│  - vector       │
│  - payload.text │
│  - payload.meta │
└─────────────────┘
        │
        │ Queried via vector similarity
        │ (no direct relationship)
        ▼
┌─────────────────┐
│ RetrievalContext│
│ (In-Memory)     │
│                 │
│  - results[]    │
│  - citations[]  │
└─────────────────┘
```

**Key Relationships**:
- ChatSession ←→ ChatMessage: **One-to-Many** (one session has many messages)
- ChatMessage → ChatSession: **Foreign Key** (cascade delete)
- BookChunk ↔ ChatMessage: **No direct relationship** (queried via semantic search)
- RetrievalContext → BookChunk: **Transient** (in-memory query results)

---

## Validation Rules Summary

### Cross-Entity Validation

1. **Session Existence**: Before creating ChatMessage, verify `session_id` exists in `chat_sessions`
2. **Mode Consistency**: If `mode = 'selected_text'`, then `selected_text` must be provided (API layer validation)
3. **Citation Presence**: Only assistant messages should have citations (enforced in service layer)
4. **Timestamp Ordering**: Within a session, messages should be chronologically ordered (natural constraint via DEFAULT NOW())

### Business Rules

1. **Selected Text Isolation**: When `mode = 'selected_text'`, retrieval service must NOT query Qdrant
2. **Citation Accuracy**: Citations must reference actual book content (validated during ingestion)
3. **Chunk Size**: Book chunks should target 512 tokens (±10%), enforced during ingestion
4. **Session Cleanup**: Inactive sessions (no activity >24h) can be pruned (future enhancement)

---

## Pydantic Models (Python)

### API Request/Response Models

```python
from pydantic import BaseModel, UUID4, Field
from enum import Enum
from datetime import datetime

class ChatMode(str, Enum):
    FULL_BOOK = "full_book"
    SELECTED_TEXT = "selected_text"

class ChatRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

# Request Models
class CreateSessionRequest(BaseModel):
    pass  # Empty body

class ChatRequest(BaseModel):
    session_id: UUID4
    question: str = Field(..., min_length=1, max_length=2000)
    mode: ChatMode
    selected_text: str | None = Field(None, max_length=10000)

# Response Models
class Citation(BaseModel):
    file: str
    section: str
    url: str

class ChatMessageResponse(BaseModel):
    message_id: UUID4
    role: ChatRole
    content: str
    citations: list[Citation] | None
    created_at: datetime

class CreateSessionResponse(BaseModel):
    session_id: UUID4
    created_at: datetime

class ChatHistoryResponse(BaseModel):
    messages: list[ChatMessageResponse]
    total_count: int
```

### Database Models

```python
# For Postgres (using asyncpg directly, not ORM)
class ChatSessionDB:
    session_id: UUID4
    created_at: datetime
    last_activity: datetime
    user_identifier: str | None

class ChatMessageDB:
    message_id: UUID4
    session_id: UUID4
    role: ChatRole
    content: str
    mode: ChatMode
    selected_text: str | None
    citations: list[dict] | None
    created_at: datetime
```

### Qdrant Models

```python
class BookChunkPayload(BaseModel):
    text: str
    file_path: str
    chapter: str
    section: str
    url_path: str
    doc_type: str
    tags: list[str]
    heading_level: int

class BookChunkPoint(BaseModel):
    id: str  # UUID
    vector: list[float]  # 1536 dimensions
    payload: BookChunkPayload
```

---

## State Transition Diagrams

### ChatSession Lifecycle

```text
┌─────────┐
│ Created │  (POST /api/v1/session)
└────┬────┘
     │
     │ First message sent
     ▼
┌─────────┐
│ Active  │  (Messages being exchanged)
└────┬────┘
     │
     │ No activity for 24h (future)
     ▼
┌──────────┐
│ Inactive │  (Eligible for cleanup)
└──────────┘
```

### ChatMessage Lifecycle

```text
┌─────────────┐
│ User sends  │  (POST /api/v1/chat with question)
│  question   │
└──────┬──────┘
       │
       │ Save to DB (role='user')
       ▼
┌─────────────┐
│  Persisted  │  (Immutable, never updated)
│ (user msg)  │
└─────────────┘

       ↓ Agent generates answer

┌─────────────┐
│   Answer    │  (role='assistant' with citations)
│  generated  │
└──────┬──────┘
       │
       │ Save to DB
       ▼
┌─────────────┐
│  Persisted  │  (Immutable, never updated)
│(assistant)  │
└─────────────┘
```

### BookChunk Lifecycle

```text
┌──────────────┐
│ Ingestion    │  (POST /api/v1/admin/ingest triggered)
│  triggered   │
└──────┬───────┘
       │
       │ Load, chunk, embed docs
       ▼
┌──────────────┐
│   Upserted   │  (Stored in Qdrant)
│  to Qdrant   │
└──────┬───────┘
       │
       │ Available for retrieval
       ▼
┌──────────────┐
│   Active     │  (Queried during chat)
└──────────────┘
       │
       │ Re-ingestion (force_reindex=true)
       ▼
┌──────────────┐
│   Updated    │  (Replaced with new vectors)
└──────────────┘
```

---

## Data Flow Example

### Full Book Mode Chat Flow

```text
1. User asks: "How do I install ROS2?"

2. POST /api/v1/chat
   {
     "session_id": "uuid-123",
     "question": "How do I install ROS2?",
     "mode": "full_book",
     "selected_text": null
   }

3. Save user message to Postgres:
   ChatMessage {
     message_id: "uuid-456",
     session_id: "uuid-123",
     role: "user",
     content: "How do I install ROS2?",
     mode: "full_book",
     selected_text: null,
     citations: null
   }

4. Query Qdrant:
   - Embed question → [0.12, -0.34, ...]
   - Search book_content collection
   - Retrieve top-5 chunks

5. RetrievalContext created:
   {
     question: "How do I install ROS2?",
     mode: "full_book",
     results: [
       { chunk_id: "uuid-789", score: 0.92, text: "To install ROS2...", file: "Module 1", section: "Installation", url: "/..." },
       { chunk_id: "uuid-790", score: 0.87, text: "Prerequisites include...", ... },
       ...
     ]
   }

6. Call OpenAI Agent with context

7. Save assistant message to Postgres:
   ChatMessage {
     message_id: "uuid-457",
     session_id: "uuid-123",
     role: "assistant",
     content: "To install ROS2, follow these steps...",
     mode: "full_book",
     selected_text: null,
     citations: [
       { file: "Module 1", section: "Installation", url: "/..." },
       ...
     ]
   }

8. Return response to frontend
```

---

**Data Model Status**: ✅ Complete - All entities, relationships, and validations defined
