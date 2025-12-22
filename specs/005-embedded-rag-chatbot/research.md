# Research & Technology Decisions: Integrated RAG Chatbot

**Feature**: 005-embedded-rag-chatbot
**Date**: 2025-12-20
**Purpose**: Document all technology choices, best practices, and design decisions

---

## 1. OpenAI Agents SDK Integration

### Decision
Use **OpenAI Chat Completions API** (not the Agents SDK) with `gpt-4-turbo` or `gpt-4o` model for answer generation.

### Rationale
- **Simplicity**: Chat Completions API is mature, well-documented, and sufficient for RAG Q&A
- **Control**: Direct control over system prompts and context injection
- **Cost**: More cost-effective than agents with function calling for simple Q&A tasks
- **Grounding**: Can enforce strict context grounding via system prompt instructions
- **Token Budget**: Easier to manage token limits with explicit context assembly

### Alternatives Considered
1. **OpenAI Assistants API** (formerly "Agents"):
   - Pros: Built-in retrieval, conversation state management
   - Cons: Higher cost, less control over retrieval, file upload overhead, overkill for our use case
2. **Langchain with OpenAI**:
   - Pros: Pre-built RAG chains, easier integration
   - Cons: Additional dependency, harder to debug, less explicit control

### Implementation Notes
```python
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

response = await client.chat.completions.create(
    model="gpt-4o",  # or gpt-4-turbo
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question}
    ],
    temperature=0.3,  # Lower temp for factual answers
    max_tokens=1000
)
```

**Token Budget Management**:
- System prompt + context: ~4000 tokens
- User question: ~100 tokens
- Response: ~1000 tokens
- Total: ~5100 tokens (well within gpt-4o's 128k context window)

---

## 2. Chunking Strategy

### Decision
Use **sentence-based semantic chunking** with:
- Target chunk size: **512 tokens** (±10% variance)
- Overlap: **50 tokens** between consecutive chunks
- Preserve code blocks, tables, and lists intact

### Rationale
- **Balance**: 512 tokens provides enough context for understanding while keeping chunks focused
- **Semantic Coherence**: Sentence boundaries prevent mid-thought cuts
- **Overlap**: Ensures no information lost at chunk boundaries, critical for technical content
- **Code Preservation**: Technical documentation relies heavily on code examples; splitting them would break semantics

### Alternatives Considered
1. **Fixed 1024-token chunks**:
   - Pros: More context per chunk, fewer chunks
   - Cons: Less precise retrieval, higher embedding costs, may mix unrelated topics
2. **Paragraph-based chunking**:
   - Pros: Natural semantic boundaries
   - Cons: Highly variable chunk sizes, some paragraphs too small/large
3. **Recursive character splitting (Langchain default)**:
   - Pros: Simple implementation
   - Cons: Breaks on arbitrary boundaries, poor for technical content

### Implementation Notes
**Library**: Use `tiktoken` for token counting, custom chunking logic

```python
import tiktoken
encoding = tiktoken.encoding_for_model("gpt-4")

def chunk_text(text: str, chunk_size: int = 512, overlap: int = 50) -> list[str]:
    # Split on sentence boundaries (., !, ?)
    # Accumulate sentences until chunk_size reached
    # Add overlap from previous chunk
    # Preserve code blocks (```...```) intact
    # Preserve tables (|...|) intact
    pass
```

**Special Handling**:
- Code blocks: Detect `````language` markers, keep entire block in one chunk (even if >512 tokens)
- Tables: Detect markdown tables (`|---|`), keep intact
- Lists: Keep list items together when possible
- Headings: Prepend section heading to each chunk for context

---

## 3. Qdrant Collection Configuration

### Decision
**Vector Dimensions**: 1536 (for `text-embedding-3-small`)
**Index Type**: HNSW with `m=16`, `ef_construct=100`
**Distance Metric**: Cosine similarity

### Rationale
- **Embedding Model**: `text-embedding-3-small` is cost-effective ($0.02/1M tokens vs $0.13 for ada-002) and performant
- **HNSW**: Best balance of speed and recall for <100k vectors (our scale: ~1000-5000 chunks)
- **Cosine**: Standard for semantic similarity, works well with normalized embeddings
- **m=16**: Good default for accuracy vs memory tradeoff
- **ef_construct=100**: Higher quality index build, acceptable for one-time ingestion

### Alternatives Considered
1. **text-embedding-3-large** (3072 dimensions):
   - Pros: Slightly better accuracy
   - Cons: 2x cost, 2x storage, slower search, overkill for book content
2. **Flat index** (brute force):
   - Pros: 100% recall
   - Cons: Slow for >1000 vectors, doesn't scale
3. **Euclidean distance**:
   - Pros: Intuitive
   - Cons: Less common for embeddings, similar performance to cosine

### Implementation Notes
```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

client = QdrantClient(url=os.getenv("QDRANT_URL"), api_key=os.getenv("QDRANT_API_KEY"))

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
```

**Payload Schema**:
```json
{
  "text": "string",
  "file_path": "string",
  "chapter": "string",
  "section": "string",
  "url_path": "string",
  "doc_type": "string",
  "tags": ["string"],
  "heading_level": "int"
}
```

**Payload Indexing**: Enable indexing on `file_path`, `chapter`, `doc_type` for filtering

---

## 4. Session-Based Authentication

### Decision
Use **UUID-based session tokens** stored in Postgres `chat_sessions` table.

### Rationale
- **Simplicity**: UUIDs are easy to generate, stateless (no signing/verification overhead)
- **Postgres Native**: Leverage existing database, no additional infrastructure (Redis, etc.)
- **Sufficient Security**: For MVP with no sensitive data, UUID collision risk is negligible
- **Future-Proof**: Can upgrade to JWT or OAuth later without frontend changes

### Alternatives Considered
1. **JWT tokens**:
   - Pros: Stateless, can include claims, industry standard
   - Cons: Overkill for MVP, requires secret management, harder to invalidate
2. **API keys**:
   - Pros: Simple
   - Cons: No session isolation, all users share same key, poor security
3. **OAuth 2.0**:
   - Pros: Industry standard, robust
   - Cons: Massive overkill for MVP, requires user management

### Implementation Notes
**Session Flow**:
1. Frontend: POST /api/v1/session → receive `session_id`
2. Frontend: Store `session_id` in localStorage
3. Frontend: Include `session_id` in every /api/v1/chat request
4. Backend: Validate `session_id` exists in Postgres

**Expiration Policy**: No expiration for MVP (sessions persist indefinitely). Future: Add `expires_at` column for 30-day expiry.

**Security Notes**:
- UUIDs are 128-bit, collision probability negligible (<1 in 1 trillion for 1 billion sessions)
- No PII stored in sessions for MVP, so data breach risk is low
- HTTPS enforced in production to prevent MITM attacks

---

## 5. Rate Limiting Implementation

### Decision
Use **slowapi** library with **in-memory storage** for MVP.

### Rationale
- **Simplicity**: slowapi is FastAPI-native, integrates seamlessly
- **In-Memory**: For MVP with single backend instance, in-memory dict is sufficient
- **Performance**: No external dependency (Redis) needed for <100 concurrent users
- **Limits**: 30 requests per minute per session (as per spec FR-025)

### Alternatives Considered
1. **fastapi-limiter** (with Redis):
   - Pros: Production-ready, scales horizontally, persistent
   - Cons: Requires Redis, overkill for MVP
2. **Custom middleware**:
   - Pros: Full control
   - Cons: More code to maintain, reinventing wheel
3. **No rate limiting**:
   - Pros: Simplest
   - Cons: Violates spec, risk of OpenAI API abuse/cost

### Implementation Notes
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=lambda: request.state.session_id)  # Custom key func

@app.post("/api/v1/chat")
@limiter.limit("30/minute")
async def chat_endpoint(request: Request, ...):
    ...
```

**Migration Path**: When scaling to multiple backend instances, replace in-memory storage with Redis backend:
```python
from slowapi.extension import Limiter
limiter = Limiter(storage_uri="redis://localhost:6379")
```

---

## 6. Docusaurus Plugin Integration

### Decision
Create a **custom React component** (not a plugin) and inject via `docusaurus.config.js` `clientModules`.

### Rationale
- **Simplicity**: No need for full plugin architecture for a single component
- **Global Injection**: `clientModules` allows chatbot to appear on all pages
- **Maintainability**: Easier to update/debug than swizzled components
- **Flexibility**: Can easily add conditional rendering (e.g., hide on certain pages)

### Alternatives Considered
1. **Swizzle existing components**:
   - Pros: Docusaurus-native approach
   - Cons: Fragile (breaks on Docusaurus updates), harder to isolate chatbot logic
2. **Custom Docusaurus plugin**:
   - Pros: Official plugin architecture
   - Cons: Overkill for single component, more boilerplate
3. **Iframe embed**:
   - Pros: Complete isolation
   - Cons: Styling challenges, cross-origin issues, poor UX

### Implementation Notes
**File**: `docs/src/components/ChatWidget/index.tsx`

**Injection** (`docs/docusaurus.config.js`):
```javascript
module.exports = {
  //... existing config
  clientModules: [
    require.resolve('./src/components/ChatWidget/init.ts')
  ]
};
```

**init.ts**:
```typescript
import React from 'react';
import ReactDOM from 'react-dom/client';
import ChatWidget from './index';

if (typeof window !== 'undefined') {
  const container = document.createElement('div');
  container.id = 'chatbot-root';
  document.body.appendChild(container);

  const root = ReactDOM.createRoot(container);
  root.render(<ChatWidget />);
}
```

**Styling**: Use CSS modules to avoid conflicts with Docusaurus theme

---

## 7. Citation Formatting

### Decision
Extract citations from **heading hierarchy** (H1 > H2 > H3) rather than frontmatter, with fallback to frontmatter `title`.

### Rationale
- **Consistency**: Not all markdown files have frontmatter, but all have headings
- **Granularity**: Heading hierarchy provides section-level precision (e.g., "ROS2 Intro > Installation > Ubuntu")
- **Links**: Can generate anchor links automatically from heading IDs
- **Frontmatter Fallback**: Use frontmatter `title` for chapter name when available

### Alternatives Considered
1. **Frontmatter only**:
   - Pros: Clean metadata
   - Cons: Missing in many files, no section-level detail
2. **File path only**:
   - Pros: Always available
   - Cons: Not user-friendly ("module-1-ros2/intro.md" vs "Module 1: ROS2 Fundamentals")
3. **Manual annotation**:
   - Pros: Perfect accuracy
   - Cons: Labor-intensive, not scalable

### Implementation Notes
**Extraction Logic**:
1. Parse markdown, extract heading hierarchy (using `markdown-it` or similar)
2. For each chunk, record heading context:
   - H1: Chapter
   - H2: Section
   - H3+: Subsection
3. Generate URL: `/{file-slug}#{heading-anchor}`

**Example**:
```markdown
# Module 1: ROS2 Fundamentals (H1)
## Introduction (H2)
### Getting Started (H3)

Content here...
```

**Extracted Metadata**:
```json
{
  "chapter": "Module 1: ROS2 Fundamentals",
  "section": "Introduction > Getting Started",
  "url_path": "/module-1-ros2/introduction#getting-started"
}
```

**Citation Format in Response**:
```json
{
  "file": "Module 1: ROS2 Fundamentals",
  "section": "Introduction > Getting Started",
  "url": "https://your-book.com/module-1-ros2/introduction#getting-started"
}
```

---

## Best Practices & Patterns

### Error Handling
- **OpenAI API**: Exponential backoff for rate limits, graceful failure messages
- **Qdrant**: Health check on startup, fallback message if unavailable
- **Postgres**: Connection pooling, retry on transient failures

### Logging
- **Structured Logging**: Use `structlog` for JSON logs
- **Levels**: DEBUG (dev), INFO (requests), WARN (degraded), ERROR (failures)
- **Context**: Include session_id, request_id, duration in all logs

### Testing
- **Mocking**: Mock OpenAI, Qdrant for unit tests (use `pytest-mock`, `responses`)
- **Test Instances**: Separate Qdrant collection and Postgres DB for integration tests
- **Fixtures**: Store sample docs and expected outputs in version control

### Deployment
- **Environment**: Use `.env` for local dev, platform env vars for production
- **Health Checks**: `/api/v1/health` endpoint for monitoring
- **Graceful Shutdown**: Handle SIGTERM to close DB connections cleanly

---

## Open Questions & Future Enhancements

### Open Questions (for MVP)
- None - all decisions resolved

### Future Enhancements
1. **Feedback Loop**: Allow users to rate answers, use feedback to improve retrieval
2. **Analytics**: Track popular questions, common topics, citation click-through
3. **Multi-Language**: Support translations of book content
4. **Fine-Tuning**: Fine-tune embedding model on book content for better retrieval
5. **Caching**: Cache frequent questions/answers in Redis
6. **Horizontal Scaling**: Move rate limiting to Redis, use multiple backend instances

---

**Research Status**: ✅ Complete - All technology decisions documented and justified
