# Feature Specification: Integrated RAG Chatbot Embedded in Published Book

**Feature Branch**: `005-embedded-rag-chatbot`
**Created**: 2025-12-20
**Status**: Draft
**Input**: User description: "Integrated RAG Chatbot Embedded in Published Book - A chatbot that answers questions strictly based on book content using OpenAI Agents, FastAPI backend, Neon Serverless Postgres for chat history, and Qdrant Cloud for vector storage. Supports Full Book Mode and Selected Text Only Mode."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask Questions About Full Book Content (Priority: P1)

A reader is studying the technical book and has a specific question about a topic covered somewhere in the book. They open the embedded chatbot, type their question in Full Book Mode, and receive an answer with citations to the relevant sections.

**Why this priority**: This is the core value proposition - enabling readers to quickly find answers within the book content without manually searching through chapters.

**Independent Test**: Can be fully tested by asking a question about any topic covered in the book and verifying the chatbot retrieves relevant content and provides accurate, cited answers.

**Acceptance Scenarios**:

1. **Given** the chatbot is in Full Book Mode and the user types a question, **When** the question relates to content in the book, **Then** the chatbot returns a relevant answer with section/page citations
2. **Given** the chatbot is in Full Book Mode and the user asks about a topic not covered in the book, **When** no relevant content is found, **Then** the chatbot responds "I don't have information about that in the book."
3. **Given** a user asks a complex question requiring multiple sections of content, **When** the chatbot retrieves multiple relevant chunks, **Then** the answer synthesizes information from all relevant sources with proper citations
4. **Given** the user is viewing chapter 3 and asks a question, **When** the answer involves content from chapters 1, 3, and 5, **Then** all relevant citations are included regardless of current reading location

---

### User Story 2 - Ask Questions About Selected Text (Priority: P2)

A reader selects a specific paragraph or section of text in the book and wants to ask questions exclusively about that selection. They highlight the text, activate Selected Text Only Mode, and ask their question knowing the answer will be grounded only in what they selected.

**Why this priority**: Provides precise, focused answers when readers want to deeply understand a specific passage without retrieving unrelated content from elsewhere in the book.

**Independent Test**: Can be tested by selecting a specific text passage, asking a question about it, and verifying the answer only uses the selected text with no retrieval from other parts of the book.

**Acceptance Scenarios**:

1. **Given** the user has selected a text passage and activated Selected Text Only Mode, **When** they ask a question answerable from the selection, **Then** the chatbot provides an answer using only the selected text
2. **Given** the user has selected text and asks a question in Selected Text Only Mode, **When** the question cannot be answered from the selection alone, **Then** the chatbot responds "I cannot answer that based on the selected text."
3. **Given** the user switches from Selected Text Only Mode to Full Book Mode, **When** they ask the same question, **Then** the chatbot searches the entire book content for the answer

---

### User Story 3 - Review Chat History Across Sessions (Priority: P3)

A reader who has previously used the chatbot returns to the book and wants to review their past questions and answers. They access their chat history and can see all previous conversations organized by session.

**Why this priority**: Enhances learning continuity by allowing readers to track their learning journey and revisit important Q&A exchanges.

**Independent Test**: Can be tested by creating multiple chat sessions, closing and reopening the book, and verifying all previous conversations are accessible and properly displayed.

**Acceptance Scenarios**:

1. **Given** a user has asked questions in a previous session, **When** they return to the book and open the chatbot, **Then** they can access their complete chat history
2. **Given** multiple chat sessions exist, **When** the user views history, **Then** sessions are organized chronologically with timestamps
3. **Given** a user starts a new conversation, **When** they create a new session, **Then** it is saved separately from previous sessions

---

### User Story 4 - Switch Between Chatbot Modes Seamlessly (Priority: P2)

A reader wants to quickly switch between asking questions about the full book and asking questions about selected text without losing context or having to restart the conversation.

**Why this priority**: Provides flexibility in how readers interact with content, supporting both broad exploration and focused deep-dives within the same session.

**Independent Test**: Can be tested by asking a question in Full Book Mode, switching to Selected Text Only Mode with a selection, then switching back, and verifying mode changes work correctly with appropriate retrieval behavior.

**Acceptance Scenarios**:

1. **Given** the chatbot is in Full Book Mode, **When** the user selects text and switches to Selected Text Only Mode, **Then** subsequent questions only use the selected text
2. **Given** the chatbot is in Selected Text Only Mode, **When** the user switches to Full Book Mode, **Then** the chatbot immediately resumes full-book retrieval
3. **Given** the user is in either mode, **When** they switch modes, **Then** the chat history is preserved and visible

---

### Edge Cases

- What happens when a user selects text spanning multiple pages or sections?
- How does the system handle questions in languages other than the book's primary language?
- What happens if Qdrant Cloud or Neon Postgres becomes temporarily unavailable?
- How does the chatbot handle very long selected text passages (e.g., entire chapters)?
- What happens when the user asks a question before book content is fully ingested into Qdrant?
- How does the system handle concurrent users asking questions simultaneously?
- What happens if the OpenAI API rate limit is reached?
- How does the chatbot handle ambiguous questions that could relate to multiple topics?
- What happens when a user's session expires while they're typing a question?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST ingest all content from the `docs/` directory into Qdrant vector database
- **FR-002**: System MUST chunk book content using semantic chunking with configurable chunk size (default 512 tokens with 50 token overlap)
- **FR-003**: System MUST generate embeddings for all chunks using OpenAI's text-embedding-3-small model
- **FR-004**: System MUST support Full Book Mode where retrieval searches across all book content
- **FR-005**: System MUST support Selected Text Only Mode where answers are grounded exclusively in user-selected text with no vector retrieval
- **FR-006**: System MUST retrieve top-5 most relevant chunks for each question in Full Book Mode using semantic similarity search
- **FR-007**: System MUST include source citations (section title, page/chapter reference) for all answers
- **FR-008**: System MUST respond with "I don't have information about that in the book." when relevant content cannot be found
- **FR-009**: System MUST store chat messages and session history in Neon Serverless Postgres
- **FR-010**: System MUST associate each chat session with a unique session ID
- **FR-011**: System MUST use OpenAI Agents SDK to generate grounded answers from retrieved context
- **FR-012**: System MUST provide a FastAPI backend with REST endpoints for chat interactions
- **FR-013**: System MUST expose an endpoint to retrieve chat history by session ID
- **FR-014**: System MUST expose an endpoint to switch between Full Book Mode and Selected Text Only Mode
- **FR-015**: System MUST expose an endpoint to ingest/re-ingest book content into Qdrant
- **FR-016**: System MUST validate that Selected Text Only Mode receives actual selected text before processing questions
- **FR-017**: System MUST embed the chatbot UI within the existing Docusaurus book interface
- **FR-018**: System MUST preserve markdown formatting and code blocks in chatbot responses
- **FR-019**: System MUST handle text selection events from the Docusaurus frontend
- **FR-020**: System MUST maintain conversation context within a session for follow-up questions
- **FR-021**: System MUST extract and store metadata (chapter, section, file path) for each chunk
- **FR-022**: System MUST use Qdrant Cloud Free Tier for vector storage with appropriate collection configuration
- **FR-023**: System MUST authenticate requests to the FastAPI backend using session-based tokens
- **FR-024**: System MUST handle OpenAI API errors gracefully and return user-friendly error messages
- **FR-025**: System MUST implement rate limiting of 30 requests per minute per session on API endpoints

### Key Entities

- **ChatMessage**: Represents a single message in a conversation (user question or assistant answer, timestamp, session reference, mode indicator, selected text if applicable)
- **ChatSession**: Represents a conversation session (unique session ID, creation timestamp, message collection, user association)
- **BookChunk**: Represents a chunk of book content (original text, embedding vector, metadata including source file, chapter, section, page reference)
- **RetrievalContext**: Represents retrieved context for answering (collection of relevant chunks, similarity scores, source citations)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can ask a question and receive a relevant answer with citations in under 3 seconds (95th percentile)
- **SC-002**: Chatbot correctly identifies when information is not in the book at least 90% of the time (no hallucinations)
- **SC-003**: Source citations are accurate and link to the correct book sections 95% of the time
- **SC-004**: System successfully handles 50 concurrent users without response degradation
- **SC-005**: Users can successfully switch between Full Book Mode and Selected Text Only Mode with mode-appropriate responses 100% of the time
- **SC-006**: Selected Text Only Mode never retrieves content outside the provided selection (100% isolation)
- **SC-007**: Chat history persists across browser sessions for all users
- **SC-008**: Book content ingestion completes for the entire documentation in under 10 minutes
- **SC-009**: Answers demonstrate coherent synthesis when multiple chunks are retrieved (measured by user acceptance testing)
- **SC-010**: System maintains 99% uptime during normal operation
- **SC-011**: API responses return appropriate HTTP status codes and error messages for all failure scenarios
- **SC-012**: Users can access their complete chat history within 2 seconds

## Constraints *(mandatory)*

### Technical Constraints

- Must use OpenAI Agents SDK or ChatKit SDKs (OpenAI's official frameworks)
- Must use FastAPI for backend implementation
- Must use Neon Serverless Postgres for chat storage (session and message persistence)
- Must use Qdrant Cloud Free Tier for vector storage
- Must integrate with existing Docusaurus book without breaking current functionality
- Must work within OpenAI API rate limits
- Must work within Qdrant Cloud Free Tier limits (1GB storage, 1 collection)

### Scope Constraints

- Chatbot only answers questions based on book content (no general knowledge queries)
- No multi-user collaborative features in MVP
- No voice or audio interaction
- No support for images or diagrams in chatbot responses (text and code only)
- No analytics dashboard in initial version

### Data Constraints

- Book content is in Markdown format with potential frontmatter
- Selected text is plain text without formatting metadata
- Chat history retention period: indefinite (until user deletion or explicit cleanup)

## Assumptions *(mandatory)*

1. **Book Content Structure**: The `docs/` directory contains well-structured Markdown files with consistent heading hierarchy
2. **User Authentication**: For MVP, assuming either public access or simple session-based identification without complex user management
3. **Language**: Book content is primarily in English
4. **Embedding Model**: OpenAI's text-embedding-3-small provides sufficient semantic search quality
5. **Chunk Size**: 512 tokens with 50 token overlap provides good balance between context and retrieval precision
6. **Concurrent Usage**: Peak concurrent users will not exceed 100 during initial deployment
7. **Selected Text Size**: Users will select reasonably sized passages (under 2000 tokens)
8. **API Keys**: OpenAI API key and Qdrant Cloud credentials will be provided via environment variables
9. **Deployment**: FastAPI backend will be deployed on a platform supporting Python 3.10+ (e.g., Render, Railway, Fly.io)
10. **Frontend Integration**: Docusaurus supports custom React components for chatbot UI embedding

## Dependencies *(mandatory)*

### External Dependencies

- **OpenAI API**: Required for embeddings (text-embedding-3-small) and agent-based answer generation
- **Qdrant Cloud**: Required for vector storage and semantic search
- **Neon Serverless Postgres**: Required for chat history and session storage
- **Docusaurus**: Existing book platform that chatbot will integrate with

### Internal Dependencies

- Docusaurus configuration must allow custom React component integration
- Book content must be accessible to the ingestion process
- Frontend must be able to detect and capture text selection events

### Third-Party Libraries

- FastAPI and dependencies (Uvicorn, Pydantic)
- OpenAI Python SDK
- Qdrant Python client
- PostgreSQL driver (asyncpg or psycopg3)
- Sentence transformers or chunking utilities
- React-based chat UI components

## Out of Scope *(mandatory)*

The following are explicitly excluded from this feature:

1. **Multi-modal Support**: No image, diagram, or video content in chatbot interactions
2. **General Knowledge**: Chatbot will not answer questions outside book content
3. **User Management**: No user registration, profiles, or role-based access control in MVP
4. **Analytics Dashboard**: No admin interface for viewing usage statistics or popular questions
5. **Export Features**: No ability to export chat history to PDF/Word/etc.
6. **Multi-language Support**: No automatic translation of questions or answers
7. **Voice Interface**: No speech-to-text or text-to-speech capabilities
8. **Collaborative Features**: No sharing conversations between users or commenting
9. **Advanced Search**: No full-text search UI separate from the chatbot
10. **Fine-tuning**: No custom fine-tuned models; using OpenAI's base models only
11. **Offline Mode**: Chatbot requires internet connection; no offline functionality
12. **Mobile App**: Web-only interface; no native mobile applications
13. **Book Editing**: Chatbot is read-only; no ability to suggest or make edits to book content
14. **Feedback Loop**: No mechanism to rate answers or improve retrieval based on user feedback (future enhancement)

## Risks *(optional)*

### Technical Risks

1. **OpenAI API Costs**: High usage could lead to unexpected API costs
   - **Mitigation**: Implement rate limiting, monitor usage, set spending alerts

2. **Retrieval Quality**: Semantic search may not always find the most relevant content
   - **Mitigation**: Tune chunk size, overlap, and top-k retrieval; test with representative questions

3. **Qdrant Free Tier Limits**: Book content may exceed 1GB storage limit
   - **Mitigation**: Monitor storage usage during ingestion; optimize embedding dimensions if needed

### Integration Risks

1. **Docusaurus Compatibility**: Custom React components may conflict with Docusaurus themes/plugins
   - **Mitigation**: Test integration early; use Docusaurus-compatible component patterns

2. **Text Selection Events**: Capturing selected text may not work reliably across all browsers
   - **Mitigation**: Test on major browsers; provide fallback manual paste option

### Operational Risks

1. **Service Availability**: Dependency on three external services (OpenAI, Qdrant, Neon)
   - **Mitigation**: Implement error handling, graceful degradation, and status monitoring

2. **Data Privacy**: Chat history may contain sensitive user queries
   - **Mitigation**: Document data retention policy; provide session deletion capability
