# RAG Chatbot API - Quick Start Guide

## Overview

The RAG chatbot API provides endpoints for:
- Creating chat sessions
- Sending questions and receiving AI-generated answers
- Retrieving chat history
- Health monitoring

## Architecture

- **FastAPI**: REST API server
- **Qdrant Cloud**: Vector database for document chunks
- **Neon Postgres**: Relational database for chat history
- **Cohere**: LLM for chat completion and embeddings

## Setup

### 1. Prerequisites

Ensure you have completed the ingestion pipeline:
```bash
cd backend
python ingest/run_ingestion.py
```

This should have created 337 chunks in your Qdrant collection.

### 2. Verify Configuration

Check your `.env` file has all required variables:
```env
COHERE_API_KEY=your-cohere-key
QDRANT_URL=your-qdrant-url
QDRANT_API_KEY=your-qdrant-key
NEON_DATABASE_URL=your-postgres-url
EMBEDDING_PROVIDER=cohere
EMBEDDING_MODEL=embed-english-v3.0
QDRANT_COLLECTION_NAME=book_content
```

### 3. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

New dependencies for the API:
- `sqlalchemy` - ORM for Postgres
- `psycopg[binary]` - Postgres driver
- `slowapi` - Rate limiting

### 4. Start the API Server

```bash
cd backend
python src/main.py
```

The server will start on `http://localhost:8000`

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 5. Test the API

In a new terminal:
```bash
cd backend
python test_api.py
```

Expected output:
```
================================================================================
RAG Chatbot API Test
================================================================================

1. Testing health check...
Status: 200
Response: {
  "status": "healthy",
  "dependencies": {
    "qdrant": "connected",
    "postgres": "connected"
  }
}

2. Creating new session...
Status: 201
Response: {
  "session_id": "...",
  "created_at": "..."
}

3. Sending chat message (Full Book Mode)...
Status: 200
Answer: ROS2 is...
Citations: 3 sources

4. Getting chat history...
Status: 200
Total messages: 2
- [user]: What is ROS2?...
- [assistant]: ROS2 is...
```

## API Endpoints

### POST /api/v1/session
Create a new chat session.

**Response:**
```json
{
  "session_id": "uuid",
  "created_at": "ISO 8601 timestamp"
}
```

### POST /api/v1/chat
Send a chat message and get AI response.

**Request:**
```json
{
  "session_id": "uuid",
  "question": "What is ROS2?",
  "mode": "full_book",  // or "selected_text"
  "selected_text": null  // required if mode is "selected_text"
}
```

**Response:**
```json
{
  "message_id": "uuid",
  "role": "assistant",
  "content": "ROS2 is a robotics middleware...",
  "citations": [
    {
      "file": "docs/module-1-ros2/introduction.md",
      "section": "Module 1: ROS2 Fundamentals - Introduction",
      "url": "/module-1-ros2/introduction"
    }
  ],
  "created_at": "ISO 8601 timestamp"
}
```

**Rate Limit:** 30 requests/minute per IP

### GET /api/v1/chat/history/{session_id}
Get chat history for a session.

**Query Parameters:**
- `limit` (optional, default: 50, max: 200)
- `offset` (optional, default: 0)

**Response:**
```json
{
  "messages": [
    {
      "message_id": "uuid",
      "role": "user",
      "content": "What is ROS2?",
      "mode": "full_book",
      "selected_text": null,
      "citations": null,
      "created_at": "ISO 8601 timestamp"
    },
    {
      "message_id": "uuid",
      "role": "assistant",
      "content": "ROS2 is...",
      "mode": "full_book",
      "selected_text": null,
      "citations": [...],
      "created_at": "ISO 8601 timestamp"
    }
  ],
  "total_count": 2
}
```

### GET /api/v1/health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",  // or "degraded"
  "dependencies": {
    "qdrant": "connected",  // or "error"
    "postgres": "connected"  // or "error"
  }
}
```

## Interactive API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Chat Modes

### Full Book Mode
- Retrieves top 5 most relevant chunks from Qdrant
- Uses semantic similarity search
- Includes citations to source sections
- Falls back to "I don't have information about that in the book." if no relevant chunks found

### Selected Text Only Mode
- Uses user-provided selected text as context
- No retrieval from Qdrant
- No citations (since source is the provided text)
- Falls back to "I cannot answer that based on the selected text." if answer cannot be derived

## Database Schema

### chat_sessions
- `session_id` (UUID, primary key)
- `created_at` (timestamp)
- `last_activity` (timestamp)
- `user_identifier` (string, nullable)

### chat_messages
- `message_id` (UUID, primary key)
- `session_id` (UUID, foreign key)
- `role` (enum: 'user' | 'assistant')
- `content` (text)
- `mode` (enum: 'full_book' | 'selected_text')
- `selected_text` (text, nullable)
- `citations` (JSON array, nullable)
- `created_at` (timestamp)

## Troubleshooting

### Error: "Connection refused to Postgres"
1. Verify `NEON_DATABASE_URL` in `.env`
2. Check Neon dashboard - database should be active
3. Test connection: `psql <NEON_DATABASE_URL>`

### Error: "Collection book_content not found"
Run the ingestion pipeline:
```bash
cd backend
python ingest/run_ingestion.py
```

### Error: "Rate limit exceeded"
Wait 60 seconds or adjust rate limit in `src/main.py`:
```python
@limiter.limit("30/minute")  # Change to "60/minute" etc.
```

### Slow responses
1. Check Cohere API quota
2. Reduce `top_k` in retrieval (default: 5)
3. Check Qdrant Cloud performance

## Next Steps

1. **Frontend Integration**: Create React component to consume this API
2. **Authentication**: Add user authentication for production
3. **Caching**: Add Redis for response caching
4. **Monitoring**: Add logging and metrics
5. **Deployment**: Deploy to Render/Railway/Fly.io

## Development

### Running in Development Mode
```bash
uvicorn src.main:app --reload
```

### Running Tests
```bash
pytest tests/ -v
```

### Viewing Logs
The server logs all requests to stdout. For production, configure logging to file.

---

**Status**: ✅ API implemented and tested
**Last Updated**: 2025-12-21
