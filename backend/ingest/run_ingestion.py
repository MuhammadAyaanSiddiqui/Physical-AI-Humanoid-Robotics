#!/usr/bin/env python3
"""
Main ingestion script for the RAG chatbot.
Orchestrates the entire ingestion pipeline: load → chunk → embed → store.
"""

import sys
import os
from pathlib import Path
import time
from typing import List, Tuple

# Add parent directory to path to import from src
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_settings
from ingest.document_loader import DocumentLoader, MarkdownDocument
from ingest.chunker import SemanticChunker, TextChunk
from ingest.metadata_extractor import MetadataExtractor, DocumentMetadata
from ingest.embedder import OpenAIEmbedder, CohereEmbedder
from ingest.qdrant_manager import QdrantManager


class IngestionOrchestrator:
    """Orchestrates the entire ingestion pipeline."""

    def __init__(self, force_reindex: bool = False):
        """
        Initialize the ingestion orchestrator.

        Args:
            force_reindex: If True, delete existing collection and re-ingest
        """
        self.settings = get_settings()
        self.force_reindex = force_reindex

        # Initialize components
        self.document_loader = DocumentLoader(self.settings.docs_directory)
        self.chunker = SemanticChunker(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap
        )
        self.metadata_extractor = MetadataExtractor()

        # Choose embedder based on provider
        if self.settings.embedding_provider == "cohere":
            if not self.settings.cohere_api_key:
                raise ValueError("COHERE_API_KEY is required when using Cohere embeddings")
            self.embedder = CohereEmbedder(
                api_key=self.settings.cohere_api_key,
                model=self.settings.embedding_model
            )
        else:  # default to openai
            if not self.settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY is required when using OpenAI embeddings")
            self.embedder = OpenAIEmbedder(
                api_key=self.settings.openai_api_key,
                model=self.settings.embedding_model
            )

        self.qdrant = QdrantManager(
            url=self.settings.qdrant_url,
            api_key=self.settings.qdrant_api_key,
            collection_name=self.settings.qdrant_collection_name
        )

    def run(self):
        """Run the complete ingestion pipeline."""
        print("=" * 80)
        print("RAG Chatbot Ingestion Pipeline")
        print("=" * 80)
        print()

        start_time = time.time()

        try:
            # Step 1: Setup Qdrant collection
            self._setup_collection()

            # Step 2: Load documents
            documents = self._load_documents()

            # Step 3: Process documents (chunk + extract metadata)
            chunks_data = self._process_documents(documents)

            # Step 4: Generate embeddings
            vectors = self._generate_embeddings(chunks_data)

            # Step 5: Upload to Qdrant
            self._upload_to_qdrant(chunks_data, vectors)

            # Step 6: Summary
            self._print_summary(start_time)

            print("\n✅ Ingestion completed successfully!")

        except Exception as e:
            print(f"\n❌ Ingestion failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    def _setup_collection(self):
        """Setup Qdrant collection."""
        print("Step 1: Setting up Qdrant collection")
        print("-" * 80)

        self.qdrant.create_collection(
            vector_size=self.embedder.get_embedding_dimension(),
            force_recreate=self.force_reindex
        )

        print()

    def _load_documents(self) -> List[MarkdownDocument]:
        """Load markdown documents from docs directory."""
        print("Step 2: Loading documents")
        print("-" * 80)

        print(f"Scanning directory: {self.settings.docs_directory}")
        document_count = self.document_loader.get_document_count()
        print(f"Found {document_count} markdown files")

        print("Loading documents...")
        documents = self.document_loader.load_documents()
        print(f"Loaded {len(documents)} documents")

        print()
        return documents

    def _process_documents(
        self,
        documents: List[MarkdownDocument]
    ) -> List[Tuple[str, dict]]:
        """
        Process documents: chunk and extract metadata.

        Args:
            documents: List of loaded documents

        Returns:
            List of (chunk_text, metadata) tuples
        """
        print("Step 3: Processing documents (chunking + metadata extraction)")
        print("-" * 80)

        all_chunks_data = []

        for i, doc in enumerate(documents, 1):
            print(f"Processing document {i}/{len(documents)}: {doc.relative_path}")

            # Extract document metadata
            doc_metadata = self.metadata_extractor.extract_metadata(
                content=doc.content,
                file_path=doc.file_path,
                relative_path=doc.relative_path,
                frontmatter=doc.frontmatter
            )

            # Chunk the document
            chunks = self.chunker.chunk_text(doc.content)
            print(f"  Created {len(chunks)} chunks")

            # Extract metadata for each chunk
            for chunk_idx, chunk in enumerate(chunks):
                metadata = self.metadata_extractor.get_chunk_metadata(
                    chunk_text=chunk.text,
                    chunk_index=chunk_idx,
                    document_metadata=doc_metadata,
                    full_document_text=doc.content
                )

                all_chunks_data.append((chunk.text, metadata))

        print(f"\nTotal chunks created: {len(all_chunks_data)}")
        print()

        return all_chunks_data

    def _generate_embeddings(self, chunks_data: List[Tuple[str, dict]]) -> List[List[float]]:
        """
        Generate embeddings for all chunks.

        Args:
            chunks_data: List of (chunk_text, metadata) tuples

        Returns:
            List of embedding vectors
        """
        print("Step 4: Generating embeddings")
        print("-" * 80)

        texts = [chunk_text for chunk_text, _ in chunks_data]

        print(f"Generating embeddings for {len(texts)} chunks...")
        print(f"Using model: {self.settings.embedding_model}")
        print("This may take several minutes depending on the number of chunks...")

        # Determine batch size based on provider (smaller for Cohere trial tier to avoid rate limits)
        batch_size = 20 if self.settings.embedding_provider == "cohere" else 100
        vectors = self.embedder.embed_texts(texts, batch_size=batch_size)

        print(f"Generated {len(vectors)} embeddings")
        print(f"Embedding dimension: {len(vectors[0]) if vectors else 0}")
        print()

        return vectors

    def _upload_to_qdrant(
        self,
        chunks_data: List[Tuple[str, dict]],
        vectors: List[List[float]]
    ):
        """
        Upload chunks and embeddings to Qdrant.

        Args:
            chunks_data: List of (chunk_text, metadata) tuples
            vectors: List of embedding vectors
        """
        print("Step 5: Uploading to Qdrant")
        print("-" * 80)

        texts = [chunk_text for chunk_text, _ in chunks_data]
        metadatas = [metadata for _, metadata in chunks_data]

        total_uploaded = self.qdrant.upload_vectors(
            texts=texts,
            vectors=vectors,
            metadatas=metadatas,
            batch_size=100
        )

        print(f"\nTotal points uploaded: {total_uploaded}")
        print()

    def _print_summary(self, start_time: float):
        """Print ingestion summary."""
        print("Step 6: Summary")
        print("-" * 80)

        # Get collection info
        info = self.qdrant.get_collection_info()

        print(f"Collection: {info.get('name')}")
        print(f"Points count: {info.get('points_count', 'N/A')}")
        print(f"Vectors count: {info.get('vectors_count', 'N/A')}")

        elapsed_time = time.time() - start_time
        minutes = int(elapsed_time // 60)
        seconds = int(elapsed_time % 60)
        print(f"Total time: {minutes}m {seconds}s")

        print()


def main():
    """Main entry point for the ingestion script."""
    import argparse

    parser = argparse.ArgumentParser(description="Ingest book content into Qdrant vector database")
    parser.add_argument(
        "--force-reindex",
        action="store_true",
        help="Delete existing collection and re-ingest from scratch"
    )

    args = parser.parse_args()

    # Check if .env file exists
    if not os.path.exists(".env"):
        print("❌ Error: .env file not found")
        print("Please create a .env file based on .env.example")
        print("Run: cp .env.example .env")
        sys.exit(1)

    # Run ingestion
    orchestrator = IngestionOrchestrator(force_reindex=args.force_reindex)
    orchestrator.run()


if __name__ == "__main__":
    main()
