"""
FastAPI application for RAG chatbot backend.
"""

from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from qdrant_client import QdrantClient
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import uuid

from src.config import get_settings
from src.database import Database
from src.models.database import ChatSession, ChatMessage, MessageRole, ChatMode
from src.models.schemas import (
    ChatRequest, ChatResponse, SessionCreateResponse,
    ChatHistoryResponse, HealthResponse, ErrorResponse, Citation
)
from src.services.retrieval import RetrievalService
from src.services.chat import ChatService
from ingest.embedder import CohereEmbedder, OpenAIEmbedder

# Initialize settings
settings = get_settings()

# Initialize FastAPI app
app = FastAPI(
    title="RAG Chatbot API",
    description="API for embedded RAG chatbot with Qdrant and Neon Postgres",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Docusaurus dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Initialize database
db = Database(settings.neon_database_url)
db.create_tables()

# Initialize Qdrant client
qdrant_client = QdrantClient(
    url=settings.qdrant_url,
    api_key=settings.qdrant_api_key
)

# Initialize embedder
if settings.embedding_provider == "cohere":
    embedder = CohereEmbedder(
        api_key=settings.cohere_api_key,
        model=settings.embedding_model
    )
else:
    embedder = OpenAIEmbedder(
        api_key=settings.openai_api_key,
        model=settings.embedding_model
    )

# Initialize retrieval service
retrieval_service = RetrievalService(
    qdrant_client=qdrant_client,
    collection_name=settings.qdrant_collection_name,
    embedder=embedder
)

# Initialize chat service
if settings.embedding_provider == "cohere":
    chat_service = ChatService(
        provider="cohere",
        api_key=settings.cohere_api_key,
        model="command-r-plus-08-2024"  # Cohere chat model
    )
else:
    chat_service = ChatService(
        provider="openai",
        api_key=settings.openai_api_key,
        model="gpt-4o-mini"  # OpenAI chat model
    )

# Dependency
def get_db():
    db_session = db.SessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()


@app.get("/")
def root():
    """Root endpoint - redirects to API documentation."""
    return {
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


@app.post("/api/v1/session", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
def create_session(db_session: Session = Depends(get_db)):
    """Create a new chat session."""
    session = ChatSession()
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    return SessionCreateResponse(
        session_id=str(session.session_id),
        created_at=session.created_at.isoformat()
    )


@app.post("/api/v1/chat", response_model=ChatResponse)
@limiter.limit("30/minute")
async def chat(chat_request: ChatRequest, request: Request, db_session: Session = Depends(get_db)):
    """
    Send a chat message and get AI response.
    Rate limit: 30 requests per minute per IP.
    """
    # Validate session exists
    session = db_session.query(ChatSession).filter(
        ChatSession.session_id == uuid.UUID(chat_request.session_id)
    ).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    # Validate selected_text for selected_text mode
    if chat_request.mode == "selected_text" and not chat_request.selected_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="selected_text is required when mode is 'selected_text'"
        )

    # Save user message
    user_message = ChatMessage(
        session_id=session.session_id,
        role=MessageRole.USER,
        content=chat_request.question,
        mode=ChatMode(chat_request.mode),
        selected_text=chat_request.selected_text if chat_request.mode == "selected_text" else None
    )
    db_session.add(user_message)
    db_session.commit()

    # Retrieve context or use selected text
    citations = None
    context = None

    if chat_request.mode == "full_book":
        # FULL BOOK MODE: Retrieve relevant chunks from Qdrant
        chunks = retrieval_service.retrieve(chat_request.question, top_k=5, score_threshold=0.5)

        if not chunks:
            # No relevant content found
            answer = "I don't have information about that in the book."
            context = None
        else:
            # Format context and get citations
            context = retrieval_service.format_context(chunks)
            citations = retrieval_service.get_citations(chunks)

    elif chat_request.mode == "selected_text":
        # SELECTED TEXT ONLY MODE: Use ONLY the selected text
        # DO NOT query Qdrant - strict isolation required
        # DO NOT retrieve any external content
        if not chat_request.selected_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="selected_text is required for selected_text mode"
            )

        # Use ONLY the selected text as context
        context = chat_request.selected_text
        # NO citations in selected_text mode (no retrieval occurred)
        citations = None

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid mode: {chat_request.mode}. Must be 'full_book' or 'selected_text'"
        )

    # Get chat history
    history_messages = db_session.query(ChatMessage).filter(
        ChatMessage.session_id == session.session_id
    ).order_by(ChatMessage.created_at).all()

    # Convert to chat service format
    from src.services.chat import ChatMessage as ChatServiceMessage
    chat_history = [
        ChatServiceMessage(role=msg.role.value, content=msg.content)
        for msg in history_messages[:-1]  # Exclude the just-added user message
    ]

    # Generate response (only if we have context or it's full book mode with chunks)
    if chat_request.mode == "full_book" and not chunks:
        answer = "I don't have information about that in the book."
    else:
        try:
            answer = chat_service.generate_response(
                question=chat_request.question,
                context=context,
                chat_history=chat_history,
                mode=chat_request.mode
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error generating response: {str(e)}"
            )

    # Save assistant message
    assistant_message = ChatMessage(
        session_id=session.session_id,
        role=MessageRole.ASSISTANT,
        content=answer,
        mode=ChatMode(chat_request.mode),
        citations=citations
    )
    db_session.add(assistant_message)
    db_session.commit()
    db_session.refresh(assistant_message)

    # Update session last activity
    session.last_activity = assistant_message.created_at
    db_session.commit()

    return ChatResponse(
        message_id=str(assistant_message.message_id),
        role=assistant_message.role.value,
        content=assistant_message.content,
        citations=[Citation(**c) for c in citations] if citations else None,
        created_at=assistant_message.created_at.isoformat()
    )


@app.get("/api/v1/chat/history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id: str,
    limit: int = 50,
    offset: int = 0,
    db_session: Session = Depends(get_db)
):
    """Retrieve chat history for a session."""
    # Validate session exists
    session = db_session.query(ChatSession).filter(
        ChatSession.session_id == uuid.UUID(session_id)
    ).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    # Get messages
    messages = db_session.query(ChatMessage).filter(
        ChatMessage.session_id == uuid.UUID(session_id)
    ).order_by(ChatMessage.created_at).offset(offset).limit(min(limit, 200)).all()

    # Get total count
    total_count = db_session.query(ChatMessage).filter(
        ChatMessage.session_id == uuid.UUID(session_id)
    ).count()

    return ChatHistoryResponse(
        messages=[msg.to_dict() for msg in messages],
        total_count=total_count
    )


@app.get("/api/v1/health", response_model=HealthResponse)
def health_check():
    """Health check endpoint."""
    dependencies = {}

    # Check Qdrant
    try:
        qdrant_client.get_collections()
        dependencies["qdrant"] = "connected"
    except Exception:
        dependencies["qdrant"] = "error"

    # Check Postgres
    try:
        with db.get_session() as session:
            session.execute(text("SELECT 1"))
        dependencies["postgres"] = "connected"
    except Exception:
        dependencies["postgres"] = "error"

    status_value = "healthy" if all(v == "connected" for v in dependencies.values()) else "degraded"

    return HealthResponse(
        status=status_value,
        dependencies=dependencies
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
