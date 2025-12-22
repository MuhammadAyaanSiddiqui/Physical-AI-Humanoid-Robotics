# RAG Chatbot Backend - Ingestion Pipeline

This directory contains the ingestion pipeline for the RAG (Retrieval-Augmented Generation) chatbot. The pipeline reads Markdown files from the `docs/` directory, chunks them semantically, generates embeddings using OpenAI, and stores them in Qdrant vector database.

## Table of Contents

- [Quick Start](#quick-start)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)

## Quick Start

```bash
# 1. Install dependencies
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Configure environment variables
cp .env.example .env
# Edit .env with your API keys

# 3. Run ingestion
python ingest/run_ingestion.py
```

## Prerequisites

- **Python 3.11+**: Required for running the backend
- **OpenAI API Key**: For generating embeddings ([Get key](https://platform.openai.com/api-keys))
- **Qdrant Cloud Account**: For vector storage ([Sign up](https://qdrant.tech/))
- **Internet Connection**: For API calls to OpenAI and Qdrant

## Installation

### 1. Create Virtual Environment

**macOS/Linux:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
```

**Windows:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Dependencies include:**
- `openai==1.10.0` - OpenAI API client
- `qdrant-client==1.7.0` - Qdrant vector database client
- `tiktoken==0.5.2` - Token counting for text chunking
- `pydantic==2.5.0` - Data validation
- `python-dotenv==1.0.0` - Environment variable management
- `markdown-it-py==3.0.0` - Markdown parsing
- `pyyaml==6.0.1` - YAML parsing for frontmatter

## Configuration

### 1. Create Environment File

```bash
cp .env.example .env
```

### 2. Edit `.env` with Your Credentials

```env
# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key-here

# Qdrant Cloud Configuration
QDRANT_URL=https://your-cluster.qdrant.io
QDRANT_API_KEY=your-qdrant-api-key-here

# Ingestion Configuration (Optional - defaults provided)
DOCS_DIRECTORY=../docs
CHUNK_SIZE=512
CHUNK_OVERLAP=50
EMBEDDING_MODEL=text-embedding-3-small
QDRANT_COLLECTION_NAME=book_content
```

### How to Get API Keys

**OpenAI API Key:**
1. Go to [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Click "Create new secret key"
3. Copy the key (starts with `sk-`)
4. Add credits to your account if needed

**Qdrant Cloud:**
1. Go to [Qdrant Cloud Console](https://cloud.qdrant.io/)
2. Create a new cluster (free tier available: 1GB)
3. Copy the cluster URL and API key from cluster details

## Usage

### Basic Ingestion

Run the ingestion pipeline to load all documents from `docs/` into Qdrant:

```bash
python ingest/run_ingestion.py
```

**Expected output:**
```
================================================================================
RAG Chatbot Ingestion Pipeline
================================================================================

Step 1: Setting up Qdrant collection
--------------------------------------------------------------------------------
Collection book_content already exists. Skipping creation.

Step 2: Loading documents
--------------------------------------------------------------------------------
Scanning directory: ../docs
Found 45 markdown files
Loading documents...
Loaded 45 documents

Step 3: Processing documents (chunking + metadata extraction)
--------------------------------------------------------------------------------
Processing document 1/45: docs/intro.md
  Created 12 chunks
Processing document 2/45: module-1-ros2/introduction.md
  Created 18 chunks
...
Total chunks created: 847

Step 4: Generating embeddings
--------------------------------------------------------------------------------
Generating embeddings for 847 chunks...
Using model: text-embedding-3-small
This may take several minutes...
Generated 847 embeddings
Embedding dimension: 1536

Step 5: Uploading to Qdrant
--------------------------------------------------------------------------------
Uploaded batch 1: 100 points (Total: 100)
Uploaded batch 2: 100 points (Total: 200)
...
Uploaded batch 9: 47 points (Total: 847)

Total points uploaded: 847

Step 6: Summary
--------------------------------------------------------------------------------
Collection: book_content
Points count: 847
Vectors count: 847
Total time: 6m 42s

✅ Ingestion completed successfully!
```

### Force Re-index

To delete the existing collection and re-ingest from scratch:

```bash
python ingest/run_ingestion.py --force-reindex
```

**Use cases for `--force-reindex`:**
- Book content has been significantly updated
- Chunking parameters have changed
- Embedding model has changed
- Testing different configurations

### Verify Ingestion

After ingestion, you can verify the collection in Qdrant:

**Using Python:**
```python
from qdrant_client import QdrantClient

client = QdrantClient(url="YOUR_QDRANT_URL", api_key="YOUR_API_KEY")
info = client.get_collection("book_content")

print(f"Points count: {info.points_count}")
print(f"Vectors count: {info.vectors_count}")
```

**Using curl:**
```bash
curl -H "api-key: YOUR_API_KEY" \
     https://your-cluster.qdrant.io/collections/book_content
```

## Project Structure

```
backend/
├── ingest/                      # Ingestion pipeline components
│   ├── __init__.py
│   ├── run_ingestion.py         # Main orchestrator script
│   ├── document_loader.py       # Loads markdown files from docs/
│   ├── chunker.py               # Semantic text chunking
│   ├── metadata_extractor.py    # Extracts headings and metadata
│   ├── embedder.py              # OpenAI embedding wrapper
│   └── qdrant_manager.py        # Qdrant collection management
├── src/                         # Source code (future: API, models, etc.)
│   ├── __init__.py
│   └── config.py                # Configuration management
├── tests/                       # Unit and integration tests
│   ├── __init__.py
│   └── unit/
│       ├── test_chunker.py
│       └── test_metadata_extractor.py
├── requirements.txt             # Python dependencies
├── .env.example                 # Example environment variables
└── README.md                    # This file
```

## Testing

### Run Unit Tests

```bash
# Run all unit tests with pytest
pytest tests/unit/ -v

# Run specific test file
python tests/unit/test_chunker.py
python tests/unit/test_metadata_extractor.py
```

### Manual Testing

Test individual components:

```python
# Test document loader
from ingest.document_loader import DocumentLoader

loader = DocumentLoader("../docs")
docs = loader.load_documents()
print(f"Loaded {len(docs)} documents")

# Test chunker
from ingest.chunker import SemanticChunker

chunker = SemanticChunker(chunk_size=512, chunk_overlap=50)
chunks = chunker.chunk_text("Your text here...")
print(f"Created {len(chunks)} chunks")

# Test metadata extractor
from ingest.metadata_extractor import MetadataExtractor

extractor = MetadataExtractor()
metadata = extractor.extract_metadata(
    content="# Heading\nContent...",
    file_path="test.md",
    relative_path="test.md",
    frontmatter={}
)
print(f"Chapter: {metadata.chapter}")
```

## Troubleshooting

### Error: "Module not found"

**Problem:** Python can't find the `ingest` or `src` modules.

**Solution:**
```bash
# Make sure you're in the backend directory
cd backend

# Make sure virtual environment is activated
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Error: "OpenAI API key invalid"

**Problem:** OpenAI API key is incorrect or not set.

**Solution:**
1. Check `.env` file exists: `ls -la .env`
2. Verify API key in `.env` starts with `sk-`
3. Test API key:
   ```bash
   curl https://api.openai.com/v1/models \
     -H "Authorization: Bearer YOUR_API_KEY"
   ```

### Error: "Connection refused to Qdrant"

**Problem:** Can't connect to Qdrant Cloud.

**Solution:**
1. Verify Qdrant URL and API key in `.env`
2. Test connection:
   ```bash
   curl -H "api-key: YOUR_API_KEY" \
        https://your-cluster.qdrant.io/collections
   ```
3. Check cluster is running in [Qdrant Console](https://cloud.qdrant.io/)

### Warning: "Failed to load [file.md]"

**Problem:** Some markdown files failed to load.

**Solution:**
- This is usually okay - the warning shows which file had an issue
- Check if the file has encoding issues or is corrupted
- Files with warnings are skipped automatically

### Slow Ingestion (>15 minutes)

**Problem:** Ingestion is taking too long.

**Causes:**
- Large number of documents (>100 files)
- OpenAI API rate limits (free tier: 3 RPM)
- Network latency

**Solutions:**
1. **Upgrade OpenAI tier**: Paid tier has 500+ RPM
2. **Reduce batch size**: Edit `embedder.py`, change `batch_size` to 50
3. **Chunk size optimization**: Reduce `CHUNK_SIZE` in `.env` to 256

### Memory Issues

**Problem:** Out of memory during embedding generation.

**Solution:**
Process documents in smaller batches. Edit `run_ingestion.py`:

```python
# In _generate_embeddings method, process in smaller batches
batch_size = 50  # Instead of 100
```

## Advanced Configuration

### Custom Chunk Size

Adjust chunking parameters in `.env`:

```env
CHUNK_SIZE=256          # Smaller chunks (faster, more precise retrieval)
CHUNK_SIZE=1024         # Larger chunks (slower, more context per chunk)
CHUNK_OVERLAP=100       # More overlap (better context continuity)
```

### Different Embedding Model

Use a different OpenAI embedding model:

```env
# More powerful (higher cost, 3072 dimensions)
EMBEDDING_MODEL=text-embedding-3-large

# Default (recommended, 1536 dimensions)
EMBEDDING_MODEL=text-embedding-3-small
```

**Note:** Changing the embedding model requires `--force-reindex` and updating `vector_size` in `qdrant_manager.py`.

### Custom Docs Directory

Point to a different documentation directory:

```env
DOCS_DIRECTORY=/path/to/other/docs
```

## Performance Benchmarks

Typical ingestion times (approximate):

| Docs Count | Chunks | Time (Free Tier) | Time (Paid Tier) |
|------------|--------|------------------|------------------|
| 10 files   | ~200   | 2-3 minutes      | <1 minute        |
| 50 files   | ~1000  | 8-10 minutes     | 2-3 minutes      |
| 100 files  | ~2000  | 15-20 minutes    | 4-5 minutes      |

**Rate limits:**
- Free tier: 3 requests/minute
- Paid tier: 500+ requests/minute

## Next Steps

After successful ingestion:

1. **Verify data in Qdrant**: Check collection has expected number of points
2. **Test retrieval**: Query Qdrant to verify embeddings work
3. **Implement chat API**: Build FastAPI endpoints for chat (next phase)
4. **Deploy backend**: Deploy to production (Render/Railway/Fly.io)

## Support

For issues or questions:
- Check [Troubleshooting](#troubleshooting) section
- Review error messages carefully
- Verify all API keys are correct
- Ensure `.env` file is properly configured

---

**Ingestion Pipeline Status**: ✅ Production-ready
**Last Updated**: 2025-12-20
