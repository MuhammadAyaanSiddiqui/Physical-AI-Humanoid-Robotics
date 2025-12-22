---
id: 002
title: Create RAG Chatbot Implementation Plan
stage: plan
date: 2025-12-20
surface: agent
model: claude-sonnet-4-5
feature: 005-embedded-rag-chatbot
branch: 005-embedded-rag-chatbot
user: ayaan
command: /sp.plan
labels: ["rag", "chatbot", "planning", "architecture", "fastapi", "openai", "qdrant", "postgres"]
links:
  spec: specs/005-embedded-rag-chatbot/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/005-embedded-rag-chatbot/plan.md
  - specs/005-embedded-rag-chatbot/research.md
  - specs/005-embedded-rag-chatbot/data-model.md
  - specs/005-embedded-rag-chatbot/quickstart.md
  - specs/005-embedded-rag-chatbot/contracts/openapi.yaml
  - CLAUDE.md
tests:
  - Constitution Check validation (passed)
  - Phase 0 research validation (7 decisions documented)
  - Phase 1 data model validation (4 entities defined)
---

## Prompt

Based on the approved RAG chatbot specification, create a complete
technical implementation plan.

Include:
1. High-level architecture diagram (textual description).
2. Folder and file structure aligned with the existing repository.
3. Ingestion pipeline design:
   - Reading content from docs/
   - Chunking strategy
   - Embedding generation
   - Vector storage in Qdrant
4. Retrieval pipeline design:
   - Semantic search using Qdrant
   - Metadata handling for citations
5. Selected Text Only Mode logic:
   - How retrieval is bypassed
   - How context is restricted
6. OpenAI Agent responsibilities:
   - Tool usage
   - Prompt grounding rules
7. FastAPI endpoint design.
8. Neon Postgres usage:
   - Tables
   - Stored data
9. Validation & testing strategy based on acceptance criteria.

Constraints:
- Follow spec-driven development principles.
- Do not write code yet.
- Optimize for clarity and hackathon evaluation.

## Response snapshot

Created comprehensive implementation plan with:

**Plan Document** (`plan.md`, 1160 lines):
- High-level architecture diagram with 3-tier design (Frontend → Backend → Services → Databases)
- Detailed project structure for backend/ and docs/ directories
- Constitution Check (7/7 items passed, no violations)
- Complete technical context (Python 3.11+, TypeScript/React, FastAPI, OpenAI, Qdrant, Neon Postgres)

**Phase 0 Research** (`research.md`):
- 7 technology decisions documented:
  1. OpenAI Chat Completions API (vs Assistants API)
  2. Sentence-based semantic chunking (512 tokens, 50 overlap)
  3. Qdrant HNSW index (1536 dims, m=16, ef_construct=100)
  4. UUID-based session tokens (vs JWT/OAuth)
  5. slowapi rate limiting (in-memory for MVP)
  6. React component injection via clientModules (vs swizzling)
  7. Heading hierarchy citation extraction (vs frontmatter)
- All decisions include rationale, alternatives considered, and implementation notes

**Phase 1 Artifacts**:

1. **Data Model** (`data-model.md`):
   - 4 entities: ChatSession, ChatMessage (Postgres), BookChunk (Qdrant), RetrievalContext (in-memory)
   - Complete SQL schemas with constraints and indexes
   - Pydantic models for API and database layers
   - State transition diagrams for all entities
   - Data flow example for Full Book Mode

2. **API Contracts** (`contracts/openapi.yaml`):
   - 5 endpoints: POST /session, POST /chat, GET /chat/history, POST /admin/ingest, GET /health
   - Complete request/response schemas with validation rules
   - Error response taxonomy (6 error codes)
   - 8 reusable component schemas

3. **Quickstart Guide** (`quickstart.md`):
   - 6-step setup process (clone → backend → ingest → frontend → verify → test)
   - Troubleshooting section (8 common issues)
   - Environment variables reference (7 required vars)
   - Useful commands for backend, frontend, database, Qdrant

**Detailed Pipeline Designs**:

1. **Ingestion Pipeline** (5 stages):
   - Document Loader → Metadata Extractor → Semantic Chunker → Embedding Generator → Qdrant Uploader
   - Chunking: 512 tokens, 50 overlap, preserve code blocks/tables
   - Metadata: file_path, chapter, section, url_path, doc_type, tags, heading_level

2. **Retrieval Pipeline** (2 modes):
   - Full Book Mode: Embed query → Qdrant search (top-5, cosine, threshold 0.7) → Citation formatter → Context assembly
   - Selected Text Only Mode: Bypass retrieval, use selected_text directly

3. **OpenAI Agent Design**:
   - System prompt template with mode-specific instructions
   - Grounding rules: strict context adherence, citation integration, hallucination prevention
   - Error handling: API failures, rate limits, token overflow

4. **FastAPI Endpoints**:
   - Detailed flow for each endpoint (9 steps for POST /chat)
   - 3 middleware: Auth (session validation), Rate Limiting (30 req/min), Error Handler (consistent format)

5. **Postgres Schema**:
   - 2 tables with indexes, foreign keys, check constraints
   - Connection pooling with asyncpg (5-20 pool size)
   - Migration strategy (SQL file + future Alembic)

**Testing Strategy**:
- Acceptance criteria mapping (SC-001 to SC-012 → specific tests)
- Testing pyramid: 70% unit, 25% integration, 5% E2E
- Test fixtures: sample_docs/, questions.json, selected_texts.json
- CI/CD strategy: on commit (unit + lint), on PR (integration + load), on deploy (health check + smoke)

**Agent Context Updated**:
- CLAUDE.md updated with Python 3.11+ (backend), TypeScript/React (frontend)

## Outcome

- ✅ Impact: Complete implementation plan ready for task breakdown
- 🧪 Tests: Constitution Check passed (7/7), All Phase 0 research resolved, All Phase 1 artifacts created
- 📁 Files: 5 files created (plan.md, research.md, data-model.md, quickstart.md, openapi.yaml), 1 file updated (CLAUDE.md)
- 🔁 Next prompts: `/sp.tasks` to generate atomic implementation tasks with Red-Green-Refactor workflow
- 🧠 Reflection: Successfully designed complete RAG architecture with clear separation of concerns (ingestion, retrieval, agent), strict isolation for Selected Text Only Mode, and comprehensive testing strategy aligned with success criteria. All 7 technology decisions justified with alternatives considered.

## Evaluation notes (flywheel)

- Failure modes observed: None - planning completed successfully with all phases
- Graders run and results (PASS/FAIL): Constitution Check PASS (7/7), Research completeness PASS (7/7 decisions), Data model completeness PASS (4/4 entities), API contract completeness PASS (5/5 endpoints)
- Prompt variant (if applicable): Standard /sp.plan workflow with Phase 0 and Phase 1
- Next experiment (smallest change to try): None required - ready for task generation
