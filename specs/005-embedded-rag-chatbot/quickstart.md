# Quickstart Guide: RAG Chatbot Setup

**Feature**: 005-embedded-rag-chatbot
**Date**: 2025-12-20
**Purpose**: Step-by-step instructions to set up and run the RAG chatbot locally

---

## Prerequisites

Before you begin, ensure you have the following installed and configured:

### Required Software
- **Python 3.11+**: [Download](https://www.python.org/downloads/)
- **Node.js 18+**: [Download](https://nodejs.org/)
- **Git**: [Download](https://git-scm.com/)

### Required Accounts & API Keys
1. **OpenAI API Key**: [Get API key](https://platform.openai.com/api-keys)
2. **Qdrant Cloud Account**: [Sign up for free tier](https://qdrant.tech/)
3. **Neon Postgres Database**: [Create free database](https://neon.tech/)

### Recommended Tools
- **Postman** or **curl** for API testing
- **VS Code** with Python and TypeScript extensions
- **Git Bash** (Windows) or Terminal (Mac/Linux)

---

## Step 1: Clone the Repository

```bash
git clone <repository-url>
cd Physical-ai-humanoid-robotics
git checkout 005-embedded-rag-chatbot
```

---

## Step 2: Backend Setup

### 2.1 Navigate to Backend Directory

```bash
cd backend
```

### 2.2 Create Python Virtual Environment

**Windows**:
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux**:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2.3 Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Expected dependencies** (from `requirements.txt`):
```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.0
python-dotenv==1.0.0
openai==1.10.0
qdrant-client==1.7.0
asyncpg==0.29.0
tiktoken==0.5.2
slowapi==0.1.9
python-multipart==0.0.6
httpx==0.26.0
pytest==7.4.4
pytest-asyncio==0.23.3
pytest-mock==3.12.0
```

### 2.4 Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` with your API keys:

```env
# OpenAI
OPENAI_API_KEY=sk-...your-key-here

# Qdrant Cloud
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your-qdrant-api-key

# Neon Postgres
NEON_DATABASE_URL=postgresql://user:password@host.neon.tech:5432/dbname

# Session Security
SESSION_SECRET_KEY=your-random-secret-key-here

# Optional: Logging
LOG_LEVEL=INFO
```

**How to get these values**:

1. **OpenAI API Key**:
   - Go to [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
   - Click "Create new secret key"
   - Copy the key (starts with `sk-`)

2. **Qdrant URL & API Key**:
   - Go to [Qdrant Cloud Console](https://cloud.qdrant.io/)
   - Create a new cluster (free tier: 1GB)
   - Copy the cluster URL and API key from cluster details

3. **Neon Database URL**:
   - Go to [Neon Console](https://console.neon.tech/)
   - Create a new project and database
   - Copy the connection string from the dashboard

### 2.5 Run Database Migrations

```bash
# Connect to Neon Postgres and run migrations
python -m src.db.run_migrations
```

Or manually via `psql`:

```bash
psql "postgresql://user:password@host.neon.tech:5432/dbname" -f src/db/migrations/001_initial.sql
```

### 2.6 Start the FastAPI Backend

```bash
python -m src.main
```

**Expected output**:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

**Verify backend is running**:
```bash
curl http://localhost:8000/api/v1/health
```

**Expected response**:
```json
{
  "status": "healthy",
  "dependencies": {
    "openai": "connected",
    "qdrant": "connected",
    "postgres": "connected"
  }
}
```

---

## Step 3: Ingest Book Content

Before using the chatbot, you must ingest the book content into Qdrant.

### 3.1 Trigger Ingestion

**Using curl**:
```bash
curl -X POST http://localhost:8000/api/v1/admin/ingest \
  -H "Content-Type: application/json" \
  -d '{"force_reindex": false}'
```

**Using Postman**:
- Method: POST
- URL: `http://localhost:8000/api/v1/admin/ingest`
- Body (JSON): `{"force_reindex": false}`

**Expected response**:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started"
}
```

### 3.2 Monitor Ingestion Progress

Watch backend logs for progress:

```
INFO: Loading markdown files from docs/
INFO: Found 127 markdown files
INFO: Chunking documents...
INFO: Generated 1847 chunks
INFO: Generating embeddings (batch 1/19)...
INFO: Uploading to Qdrant (batch 1/19)...
...
INFO: Ingestion complete! 1847 chunks uploaded to Qdrant
INFO: Total time: 6m 42s
```

**Expected duration**: 5-10 minutes (depending on book size and OpenAI API rate limits)

---

## Step 4: Frontend Setup

### 4.1 Navigate to Docs Directory

Open a **new terminal** (keep backend running) and navigate to the docs directory:

```bash
cd docs
```

### 4.2 Install Node Dependencies

```bash
npm install
```

**Expected output**:
```
added 1234 packages in 30s
```

### 4.3 Configure Backend API URL

Edit `docs/src/services/chatApi.ts` to point to your backend:

```typescript
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';
```

For local development, this defaults to `http://localhost:8000/api/v1`.

### 4.4 Start Docusaurus Development Server

```bash
npm run start
```

**Expected output**:
```
Starting the development server...
[SUCCESS] Docusaurus website is running at: http://localhost:3000/
```

The browser should automatically open `http://localhost:3000`.

---

## Step 5: Verify Integration

### 5.1 Test Chatbot UI

1. Open `http://localhost:3000` in your browser
2. Look for the chatbot widget in the **bottom-right corner**
3. Click the chatbot icon to open the chat interface

### 5.2 Test Full Book Mode

1. In the chatbot, ensure **"Full Book Mode"** is selected
2. Type a question about the book content, e.g.:
   ```
   How do I install ROS2?
   ```
3. Press Enter or click Send

**Expected behavior**:
- Loading indicator appears
- Within 3 seconds, you receive an answer with citations
- Citations are clickable links to book sections

### 5.3 Test Selected Text Only Mode

1. Select some text from the book page (highlight a paragraph)
2. In the chatbot, click **"Switch to Selected Text Mode"**
3. The selected text should appear in the chatbot
4. Ask a question about the selected text:
   ```
   What does this paragraph explain?
   ```

**Expected behavior**:
- Answer is grounded only in the selected text
- No retrieval from the rest of the book
- If question can't be answered from selection: "I cannot answer that based on the selected text."

### 5.4 Test Chat History

1. Ask several questions in the same session
2. Refresh the browser page
3. Open the chatbot again

**Expected behavior**:
- Previous conversation history is loaded
- All messages are displayed chronologically
- Session persists across page reloads

---

## Step 6: Run Tests

### 6.1 Backend Unit Tests

```bash
cd backend
pytest tests/unit/ -v
```

**Expected output**:
```
tests/unit/test_chunker.py::test_chunk_text PASSED
tests/unit/test_retrieval.py::test_semantic_search PASSED
tests/unit/test_agent.py::test_grounding_rules PASSED
...
========== 24 passed in 3.42s ==========
```

### 6.2 Backend Integration Tests

**Note**: Requires test Qdrant collection and Postgres database

```bash
pytest tests/integration/ -v
```

### 6.3 Frontend Tests

```bash
cd docs
npm run test
```

---

## Troubleshooting

### Issue: "Module not found" errors

**Solution**: Ensure virtual environment is activated and dependencies installed:
```bash
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### Issue: "Connection refused" to Qdrant

**Solution**: Verify Qdrant URL and API key in `.env`:
```bash
curl -H "api-key: YOUR_API_KEY" https://your-cluster.qdrant.io/collections
```

### Issue: "Connection refused" to Postgres

**Solution**: Verify Neon database URL:
```bash
psql "YOUR_NEON_DATABASE_URL" -c "SELECT 1;"
```

### Issue: "OpenAI API key invalid"

**Solution**: Check API key is correct and has credits:
- Go to [OpenAI Usage](https://platform.openai.com/usage)
- Verify API key is active

### Issue: Ingestion takes too long (>15 minutes)

**Solution**: Check OpenAI API rate limits:
- Free tier: 3 RPM (requests per minute)
- Paid tier: 500+ RPM
- Consider batching or reducing chunk count

### Issue: Chatbot widget not appearing

**Solution**:
1. Check browser console for errors (F12)
2. Verify `clientModules` in `docusaurus.config.js`
3. Clear browser cache and hard refresh (Ctrl+Shift+R)

### Issue: "Rate limit exceeded" error

**Solution**: Wait 1 minute (30 requests/minute limit) or increase limit in `src/middleware/rate_limit.py`

---

## Next Steps

After verifying the chatbot works locally:

1. **Run Load Tests**: Test with 50 concurrent users (see `tests/load/`)
2. **Deploy Backend**: Deploy FastAPI to Render/Railway/Fly.io
3. **Deploy Frontend**: Deploy Docusaurus to Vercel/Netlify
4. **Configure Production Env**: Update `.env` with production URLs
5. **Monitor Performance**: Set up logging and monitoring (SC-010)

---

## Useful Commands

### Backend

```bash
# Start server
python -m src.main

# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_chunker.py -v

# Generate coverage report
pytest --cov=src tests/

# Lint code
ruff check src/

# Type check
mypy src/
```

### Frontend

```bash
# Start dev server
npm run start

# Build for production
npm run build

# Serve production build
npm run serve

# Run tests
npm run test

# Lint code
npm run lint
```

### Database

```bash
# Connect to Neon Postgres
psql "YOUR_NEON_DATABASE_URL"

# Run migrations
psql "YOUR_NEON_DATABASE_URL" -f backend/src/db/migrations/001_initial.sql

# Query chat sessions
psql "YOUR_NEON_DATABASE_URL" -c "SELECT * FROM chat_sessions LIMIT 10;"

# Query chat messages
psql "YOUR_NEON_DATABASE_URL" -c "SELECT * FROM chat_messages WHERE session_id='YOUR_SESSION_ID';"
```

### Qdrant

```bash
# List collections
curl -H "api-key: YOUR_API_KEY" https://your-cluster.qdrant.io/collections

# Get collection info
curl -H "api-key: YOUR_API_KEY" https://your-cluster.qdrant.io/collections/book_content

# Count vectors
curl -H "api-key: YOUR_API_KEY" https://your-cluster.qdrant.io/collections/book_content/points/count
```

---

## Environment Variables Reference

| Variable              | Description                          | Example                                      | Required |
|-----------------------|--------------------------------------|----------------------------------------------|----------|
| OPENAI_API_KEY        | OpenAI API key                       | `sk-...`                                     | Yes      |
| QDRANT_URL            | Qdrant cluster URL                   | `https://xyz.qdrant.io`                      | Yes      |
| QDRANT_API_KEY        | Qdrant API key                       | `abc123...`                                  | Yes      |
| NEON_DATABASE_URL     | Postgres connection string           | `postgresql://user:pass@host:5432/db`        | Yes      |
| SESSION_SECRET_KEY    | Secret for session tokens            | `random-string-here`                         | Yes      |
| LOG_LEVEL             | Logging verbosity                    | `INFO` / `DEBUG`                             | No       |
| REACT_APP_API_URL     | Backend API URL (frontend)           | `http://localhost:8000/api/v1`               | No       |

---

**Quickstart Status**: ✅ Complete - Ready for local development and testing
