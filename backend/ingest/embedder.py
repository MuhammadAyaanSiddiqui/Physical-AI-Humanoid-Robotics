"""
Embedder wrapper for generating embeddings from text chunks.
Supports both OpenAI and Cohere providers.
"""

from typing import List
import time


class OpenAIEmbedder:
    """Wrapper for OpenAI embedding API."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        """
        Initialize the embedder.

        Args:
            api_key: OpenAI API key
            model: Embedding model name
        """
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.embedding_dimension = 1536  # text-embedding-3-small dimension

    def embed_texts(self, texts: List[str], batch_size: int = 100) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed
            batch_size: Number of texts to process in each API call

        Returns:
            List of embedding vectors (each is a list of floats)
        """
        if not texts:
            return []

        all_embeddings = []

        # Process in batches to respect API limits
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = self._embed_batch(batch)
            all_embeddings.extend(batch_embeddings)

            # Add small delay to avoid rate limiting
            if i + batch_size < len(texts):
                time.sleep(0.1)

        return all_embeddings

    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a single batch of texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        try:
            response = self.client.embeddings.create(
                input=texts,
                model=self.model
            )

            # Extract embeddings in order
            embeddings = [item.embedding for item in response.data]
            return embeddings

        except Exception as e:
            print(f"Error generating embeddings: {e}")
            raise

    def embed_single(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text string to embed

        Returns:
            Embedding vector (list of floats)
        """
        embeddings = self.embed_texts([text])
        return embeddings[0] if embeddings else []

    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings produced by this model.

        Returns:
            Embedding dimension (1536 for text-embedding-3-small)
        """
        return self.embedding_dimension


class CohereEmbedder:
    """Wrapper for Cohere embedding API."""

    def __init__(self, api_key: str, model: str = "embed-english-v3.0"):
        """
        Initialize the embedder.

        Args:
            api_key: Cohere API key
            model: Embedding model name (embed-english-v3.0 or embed-multilingual-v3.0)
        """
        import cohere
        self.client = cohere.ClientV2(api_key=api_key)
        self.model = model
        self.embedding_dimension = 1024  # Cohere v3 dimension
        self.input_type = "search_document"  # For indexing documents

    def embed_texts(self, texts: List[str], batch_size: int = 96) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed
            batch_size: Number of texts to process in each API call (Cohere max: 96)

        Returns:
            List of embedding vectors (each is a list of floats)
        """
        if not texts:
            return []

        all_embeddings = []

        # Process in batches to respect API limits (Cohere: max 96 texts per request)
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = self._embed_batch(batch)
            all_embeddings.extend(batch_embeddings)

            # Add delay to avoid rate limiting (Cohere trial tier: 100k tokens/min limit)
            if i + batch_size < len(texts):
                time.sleep(20)  # 20 seconds between batches to stay under rate limit

        return all_embeddings

    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a single batch of texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        try:
            response = self.client.embed(
                texts=texts,
                model=self.model,
                input_type=self.input_type,
                embedding_types=["float"]
            )

            # Extract embeddings
            embeddings = response.embeddings.float_
            return embeddings

        except Exception as e:
            print(f"Error generating embeddings: {e}")
            raise

    def embed_single(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text string to embed

        Returns:
            Embedding vector (list of floats)
        """
        embeddings = self.embed_texts([text])
        return embeddings[0] if embeddings else []

    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings produced by this model.

        Returns:
            Embedding dimension (1024 for Cohere v3)
        """
        return self.embedding_dimension
