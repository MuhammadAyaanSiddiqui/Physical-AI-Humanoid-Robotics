"""
Retrieval service for querying Qdrant vector database.
"""

from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import ScoredPoint
from pydantic import BaseModel


class RetrievedChunk(BaseModel):
    """A retrieved chunk with metadata and relevance score."""
    text: str
    file_path: str
    chapter: str
    section: str
    url_path: str
    score: float


class RetrievalService:
    """Service for retrieving relevant book chunks from Qdrant."""

    def __init__(
        self,
        qdrant_client: QdrantClient,
        collection_name: str,
        embedder
    ):
        """
        Initialize the retrieval service.

        Args:
            qdrant_client: Qdrant client instance
            collection_name: Name of the Qdrant collection
            embedder: Embedder instance (OpenAI or Cohere)
        """
        self.client = qdrant_client
        self.collection_name = collection_name
        self.embedder = embedder

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.5
    ) -> List[RetrievedChunk]:
        """
        Retrieve the most relevant chunks for a query.

        Args:
            query: User's question
            top_k: Number of chunks to retrieve
            score_threshold: Minimum similarity score (0-1)

        Returns:
            List of retrieved chunks with metadata
        """
        # For Cohere: set input_type to search_query for retrieval
        if hasattr(self.embedder, 'input_type'):
            original_input_type = self.embedder.input_type
            self.embedder.input_type = "search_query"

        # Generate embedding for the query
        query_vector = self.embedder.embed_single(query)

        # Restore original input_type
        if hasattr(self.embedder, 'input_type'):
            self.embedder.input_type = original_input_type

        # Search Qdrant
        search_results = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=top_k,
            score_threshold=score_threshold
        ).points

        # Convert to RetrievedChunk objects
        chunks = []
        for result in search_results:
            chunk = RetrievedChunk(
                text=result.payload.get("text", ""),
                file_path=result.payload.get("file_path", ""),
                chapter=result.payload.get("chapter", ""),
                section=result.payload.get("section", ""),
                url_path=result.payload.get("url_path", ""),
                score=result.score
            )
            chunks.append(chunk)

        return chunks

    def format_context(self, chunks: List[RetrievedChunk]) -> str:
        """
        Format retrieved chunks into context for the LLM.

        Args:
            chunks: List of retrieved chunks

        Returns:
            Formatted context string
        """
        if not chunks:
            return ""

        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(
                f"[Source {i}] {chunk.chapter} - {chunk.section}\n"
                f"{chunk.text}\n"
            )

        return "\n".join(context_parts)

    def get_citations(self, chunks: List[RetrievedChunk]) -> List[Dict[str, str]]:
        """
        Extract citation metadata from chunks.

        Args:
            chunks: List of retrieved chunks

        Returns:
            List of citation objects
        """
        citations = []
        for chunk in chunks:
            citations.append({
                "file": chunk.file_path,
                "section": f"{chunk.chapter} - {chunk.section}",
                "url": chunk.url_path
            })

        return citations
