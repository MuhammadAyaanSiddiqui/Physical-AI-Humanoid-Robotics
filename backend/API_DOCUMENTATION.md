# RAG Chatbot API Documentation

**Version**: 1.0.0
**Base URL**: `http://localhost:8000` (development) | `https://your-domain.com` (production)
**Date**: 2025-12-22

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Rate Limiting](#rate-limiting)
4. [Endpoints](#endpoints)
   - [Root](#get-)
   - [Health Check](#get-apiv1health)
   - [Create Session](#post-apiv1session)
   - [Send Chat Message](#post-apiv1chat)
   - [Get Chat History](#get-apiv1chathistorysession_id)
5. [Data Models](#data-models)
6. [Error Handling](#error-handling)
7. [Integration Guide](#integration-guide)

---

## Overview

The RAG Chatbot API provides endpoints for interacting with a Retrieval-Augmented Generation chatbot built on:

- **Vector Database**: Qdrant Cloud (semantic search)
- **Relational Database**: Neon Serverless Postgres (chat history)
- **LLM Provider**: OpenAI (gpt-4o-mini) or Cohere (command-r-plus-08-2024)
- **Embeddings**: OpenAI (text-embedding-3-small) or Cohere (embed-english-v3.0)

### Key Features

- **Full Book Mode**: Semantic retrieval across entire book content with citations
- **Selected Text Only Mode**: Answer questions strictly from user-provided text
- **Session Management**: Persistent chat history across sessions
- **Rate Limiting**: 30 requests/minute per IP
- **Anti-Hallucination**: Strict grounding rules, fallback responses

---

## Authentication

**Current**: No authentication required (MVP)
**Future**: Session-based authentication with user tokens

---

## Rate Limiting

- **Limit**: 30 requests per minute per IP address
- **Applied To**: `/api/v1/chat` endpoint
- **Response**: HTTP 429 when exceeded
- **Headers**:
  - `X-RateLimit-Limit`: Maximum requests allowed
  - `X-RateLimit-Remaining`: Requests remaining
  - `X-RateLimit-Reset`: Time when limit resets

---

## Endpoints

### GET `/`

Root endpoint providing API information and available endpoints.

**Response**: `200 OK`

```json
{
  "message": "RAG Chatbot API is running!",
  "version": "1.0.0",
  "docs": "/docs",
  "health": "/api/v1/health",
  "endpoints": {
    "create_session": "POST /api/v1/session",
    "send_message": "POST /api/v1/chat",
    "get_history": "GET /api/v1/chat/history/{session_id}"
  }
}
```

---

### GET `/api/v1/health`

Health check endpoint for monitoring service status.

**Response**: `200 OK`

```json
{
  "status": "healthy",
  "dependencies": {
    "qdrant": "connected",
    "postgres": "connected"
  }
}
```

**Degraded Status**: `200 OK` with `"status": "degraded"` if any dependency fails

---

### POST `/api/v1/session`

Create a new chat session.

**Request Body**: None required

**Response**: `201 Created`

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": "2025-12-22T12:00:00.000000"
}
```

**Example**:

```bash
curl -X POST http://localhost:8000/api/v1/session
```

---

### POST `/api/v1/chat`

Send a chat message and receive AI response with citations.

**Rate Limit**: 30 requests/minute per IP

#### Request Body

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "question": "What is ROS2?",
  "mode": "full_book",
  "selected_text": null
}
```

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `session_id` | string (UUID) | ✅ Yes | Chat session identifier |
| `question` | string | ✅ Yes | User's question |
| `mode` | string | ✅ Yes | `"full_book"` or `"selected_text"` |
| `selected_text` | string | ⚠️ Conditional | Required if `mode == "selected_text"` |

#### Response

**Success**: `200 OK`

```json
{
  "message_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "role": "assistant",
  "content": "ROS 2 (Robot Operating System 2) is an industry-standard middleware framework for building robot applications...",
  "citations": [
    {
      "file": "docs/module-1-ros2/ch1-fundamentals/installation.md",
      "section": "ROS 2 Humble Installation - Overview",
      "url": "/docs/module-1-ros2/ch1-fundamentals/installation"
    }
  ],
  "created_at": "2025-12-22T12:00:01.500000"
}
```

**Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `message_id` | string (UUID) | Unique message identifier |
| `role` | string | Always `"assistant"` for responses |
| `content` | string | AI-generated answer |
| `citations` | array | Source references (null in selected_text mode) |
| `created_at` | string (ISO 8601) | Timestamp of message creation |

#### Citation Object

```json
{
  "file": "docs/path/to/file.md",
  "section": "Chapter Title - Section Name",
  "url": "/docs/path/to/file"
}
```

#### Modes

##### Full Book Mode

- **Mode**: `"full_book"`
- **Behavior**: Semantic search across entire book content in Qdrant
- **Retrieval**: Top-5 most relevant chunks (score > 0.5)
- **Citations**: ✅ Included
- **Fallback**: `"I don't have information about that in the book."`

**Example**:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "question": "How do I install ROS2?",
    "mode": "full_book",
    "selected_text": null
  }'
```

##### Selected Text Only Mode

- **Mode**: `"selected_text"`
- **Behavior**: Answer ONLY from provided text (no Qdrant retrieval)
- **Retrieval**: ❌ None (strict isolation)
- **Citations**: ❌ None (always null)
- **Fallback**: `"I could not find this information in the provided text."`

**Example**:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "550e8400-e29b-41d4-a716-446655440000",
    "question": "What communication protocol does ROS 2 use?",
    "mode": "selected_text",
    "selected_text": "ROS 2 uses DDS (Data Distribution Service) for communication between nodes."
  }'
```

#### Error Responses

**400 Bad Request** - Invalid request

```json
{
  "detail": "selected_text is required when mode is 'selected_text'"
}
```

**404 Not Found** - Session not found

```json
{
  "detail": "Session not found"
}
```

**429 Too Many Requests** - Rate limit exceeded

```json
{
  "detail": "Rate limit exceeded"
}
```

**500 Internal Server Error** - Server error

```json
{
  "detail": "Error generating response: <error_message>"
}
```

---

### GET `/api/v1/chat/history/{session_id}`

Retrieve chat history for a session.

#### URL Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string (UUID) | Chat session identifier |

#### Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | integer | 50 | Maximum messages to return (max: 200) |
| `offset` | integer | 0 | Number of messages to skip |

#### Response

**Success**: `200 OK`

```json
{
  "messages": [
    {
      "message_id": "uuid",
      "session_id": "uuid",
      "role": "user",
      "content": "What is ROS2?",
      "mode": "full_book",
      "selected_text": null,
      "citations": null,
      "created_at": "2025-12-22T12:00:00.000000"
    },
    {
      "message_id": "uuid",
      "session_id": "uuid",
      "role": "assistant",
      "content": "ROS 2 is...",
      "mode": "full_book",
      "selected_text": null,
      "citations": [...],
      "created_at": "2025-12-22T12:00:01.500000"
    }
  ],
  "total_count": 10
}
```

**Example**:

```bash
curl http://localhost:8000/api/v1/chat/history/550e8400-e29b-41d4-a716-446655440000?limit=20&offset=0
```

**Error**: `404 Not Found` if session doesn't exist

---

## Data Models

### ChatRequest

```typescript
{
  session_id: string;        // UUID
  question: string;          // User's question
  mode: "full_book" | "selected_text";
  selected_text?: string;    // Required if mode === "selected_text"
}
```

### ChatResponse

```typescript
{
  message_id: string;        // UUID
  role: "assistant";
  content: string;           // AI answer
  citations: Citation[] | null;
  created_at: string;        // ISO 8601
}
```

### Citation

```typescript
{
  file: string;              // File path
  section: string;           // Section title
  url: string;               // Docusaurus URL
}
```

### ChatHistoryResponse

```typescript
{
  messages: ChatMessage[];
  total_count: number;
}
```

### ChatMessage

```typescript
{
  message_id: string;        // UUID
  session_id: string;        // UUID
  role: "user" | "assistant";
  content: string;
  mode: "full_book" | "selected_text";
  selected_text: string | null;
  citations: Citation[] | null;
  created_at: string;        // ISO 8601
}
```

---

## Error Handling

### Standard Error Response

```json
{
  "detail": "Error message"
}
```

### HTTP Status Codes

| Code | Meaning | Example |
|------|---------|---------|
| 200 | Success | Message sent successfully |
| 201 | Created | Session created |
| 400 | Bad Request | Invalid mode or missing selected_text |
| 404 | Not Found | Session not found |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | LLM API error |

### Common Error Scenarios

#### Missing selected_text in selected_text mode

```json
{
  "detail": "selected_text is required when mode is 'selected_text'"
}
```

#### Invalid mode

```json
{
  "detail": "Invalid mode: invalid_mode. Must be 'full_book' or 'selected_text'"
}
```

#### Session not found

```json
{
  "detail": "Session not found"
}
```

#### LLM API error

```json
{
  "detail": "Error generating response: OpenAI API error: <details>"
}
```

---

## Integration Guide

### 1. Create a Session

```javascript
const createSession = async () => {
  const response = await fetch('http://localhost:8000/api/v1/session', {
    method: 'POST',
  });
  const data = await response.json();
  return data.session_id;
};
```

### 2. Send a Message (Full Book Mode)

```javascript
const askQuestion = async (sessionId, question) => {
  const response = await fetch('http://localhost:8000/api/v1/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      session_id: sessionId,
      question: question,
      mode: 'full_book',
      selected_text: null,
    }),
  });
  const data = await response.json();
  return data;
};
```

### 3. Send a Message (Selected Text Mode)

```javascript
const askAboutSelection = async (sessionId, question, selectedText) => {
  const response = await fetch('http://localhost:8000/api/v1/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      session_id: sessionId,
      question: question,
      mode: 'selected_text',
      selected_text: selectedText,
    }),
  });
  const data = await response.json();
  return data;
};
```

### 4. Get Chat History

```javascript
const getHistory = async (sessionId, limit = 50, offset = 0) => {
  const response = await fetch(
    `http://localhost:8000/api/v1/chat/history/${sessionId}?limit=${limit}&offset=${offset}`
  );
  const data = await response.json();
  return data;
};
```

### 5. Complete Example

```javascript
// Initialize
const sessionId = await createSession();

// Ask a question
const response1 = await askQuestion(sessionId, "What is ROS2?");
console.log(response1.content);
console.log(response1.citations);

// Ask about selected text
const selectedText = "ROS 2 uses DDS for communication.";
const response2 = await askAboutSelection(
  sessionId,
  "What protocol does ROS 2 use?",
  selectedText
);
console.log(response2.content);

// Get history
const history = await getHistory(sessionId);
console.log(`Total messages: ${history.total_count}`);
```

---

## Performance Characteristics

### Latency

- **Session Creation**: <50ms
- **Full Book Mode**: 2-5 seconds (embedding + retrieval + LLM)
- **Selected Text Mode**: 1-3 seconds (no retrieval, faster)
- **History Retrieval**: <100ms

### Throughput

- **Rate Limit**: 30 requests/minute per IP
- **Concurrent Users**: Supports 50+ concurrent users
- **Database Connections**: Pool of 5, max overflow 10

### Retrieval Parameters

- **Top-K**: 5 chunks per query
- **Score Threshold**: 0.5 (cosine similarity)
- **Embedding Dimensions**: 1024 (Cohere) or 1536 (OpenAI)
- **LLM Temperature**: 0.7
- **Max Tokens**: 500

---

## OpenAPI Schema

Interactive API documentation available at:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

## Database Schema

### Tables

#### `chat_sessions`

| Column | Type | Constraints |
|--------|------|-------------|
| session_id | UUID | PRIMARY KEY |
| created_at | TIMESTAMP | NOT NULL |
| last_activity | TIMESTAMP | NOT NULL |
| user_identifier | VARCHAR(255) | NULLABLE |

#### `chat_messages`

| Column | Type | Constraints |
|--------|------|-------------|
| message_id | UUID | PRIMARY KEY |
| session_id | UUID | FOREIGN KEY → chat_sessions |
| role | ENUM('user', 'assistant') | NOT NULL |
| content | TEXT | NOT NULL |
| mode | ENUM('full_book', 'selected_text') | NOT NULL |
| selected_text | TEXT | NULLABLE |
| citations | JSON | NULLABLE |
| created_at | TIMESTAMP | NOT NULL |

---

## Versioning

**Current Version**: 1.0.0

All endpoints are prefixed with `/api/v1/` for future versioning support.

---

## Support

For issues or questions:

- **Documentation**: This file + `/docs` endpoint
- **GitHub Issues**: https://github.com/your-repo/issues
- **Health Check**: `/api/v1/health`

---

**Last Updated**: 2025-12-22
**API Version**: 1.0.0
**Backend Status**: Production Ready ✅
