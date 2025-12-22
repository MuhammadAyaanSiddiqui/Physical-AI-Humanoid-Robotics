"""
Qdrant manager for creating collections and storing embeddings.
"""

from typing import List, Dict
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PayloadSchemaType
)
import uuid


class QdrantManager:
    """Manages Qdrant collection and vector storage."""

    def __init__(self, url: str, api_key: str, collection_name: str = "book_content"):
        """
        Initialize the Qdrant manager.

        Args:
            url: Qdrant cluster URL
            api_key: Qdrant API key
            collection_name: Name of the collection
        """
        self.client = QdrantClient(url=url, api_key=api_key)
        self.collection_name = collection_name

    def create_collection(
        self,
        vector_size: int = 1536,
        distance: Distance = Distance.COSINE,
        force_recreate: bool = False
    ):
        """
        Create or recreate the Qdrant collection.

        Args:
            vector_size: Dimension of embedding vectors
            distance: Distance metric (COSINE, EUCLID, DOT)
            force_recreate: If True, delete existing collection and recreate
        """
        # Check if collection exists
        collections = self.client.get_collections().collections
        collection_exists = any(c.name == self.collection_name for c in collections)

        if collection_exists:
            if force_recreate:
                print(f"Deleting existing collection: {self.collection_name}")
                self.client.delete_collection(collection_name=self.collection_name)
            else:
                print(f"Collection {self.collection_name} already exists. Skipping creation.")
                return

        # Create collection
        print(f"Creating collection: {self.collection_name}")
        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=distance
            ),
            hnsw_config={
                "m": 16,
                "ef_construct": 100
            }
        )

        # Create payload indexes for filtering
        self._create_payload_indexes()

        print(f"Collection {self.collection_name} created successfully")

    def _create_payload_indexes(self):
        """Create indexes on payload fields for efficient filtering."""
        # Index file_path
        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="file_path",
            field_schema=PayloadSchemaType.KEYWORD
        )

        # Index chapter
        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="chapter",
            field_schema=PayloadSchemaType.KEYWORD
        )

        # Index doc_type
        self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="doc_type",
            field_schema=PayloadSchemaType.KEYWORD
        )

        print("Payload indexes created")

    def upload_vectors(
        self,
        texts: List[str],
        vectors: List[List[float]],
        metadatas: List[Dict],
        batch_size: int = 100
    ) -> int:
        """
        Upload vectors to Qdrant collection.

        Args:
            texts: List of text chunks
            vectors: List of embedding vectors
            metadatas: List of metadata dicts for each chunk
            batch_size: Number of points to upload in each batch

        Returns:
            Number of points uploaded
        """
        if not texts or not vectors or not metadatas:
            print("Warning: Empty data provided for upload")
            return 0

        if not (len(texts) == len(vectors) == len(metadatas)):
            raise ValueError("texts, vectors, and metadatas must have the same length")

        total_uploaded = 0

        # Upload in batches
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_vectors = vectors[i:i + batch_size]
            batch_metadatas = metadatas[i:i + batch_size]

            points = self._create_points(batch_texts, batch_vectors, batch_metadatas)

            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )

            total_uploaded += len(points)
            print(f"Uploaded batch {i // batch_size + 1}: {len(points)} points (Total: {total_uploaded})")

        return total_uploaded

    def _create_points(
        self,
        texts: List[str],
        vectors: List[List[float]],
        metadatas: List[Dict]
    ) -> List[PointStruct]:
        """
        Create Qdrant points from texts, vectors, and metadata.

        Args:
            texts: List of text chunks
            vectors: List of embedding vectors
            metadatas: List of metadata dicts

        Returns:
            List of PointStruct objects
        """
        points = []

        for text, vector, metadata in zip(texts, vectors, metadatas):
            # Create payload
            payload = {
                'text': text,
                'file_path': metadata.get('file_path', ''),
                'chapter': metadata.get('chapter', ''),
                'section': metadata.get('section', ''),
                'url_path': metadata.get('url_path', ''),
                'doc_type': metadata.get('doc_type', 'documentation'),
                'heading_level': metadata.get('heading_level', 0),
                'chunk_index': metadata.get('chunk_index', 0)
            }

            # Create point with UUID
            point = PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload=payload
            )

            points.append(point)

        return points

    def get_collection_info(self) -> Dict:
        """
        Get information about the collection.

        Returns:
            Dict with collection information
        """
        try:
            info = self.client.get_collection(collection_name=self.collection_name)
            return {
                'name': self.collection_name,
                'vectors_count': info.vectors_count,
                'points_count': info.points_count,
                'status': info.status
            }
        except Exception as e:
            return {
                'name': self.collection_name,
                'error': str(e)
            }

    def collection_exists(self) -> bool:
        """
        Check if the collection exists.

        Returns:
            True if collection exists, False otherwise
        """
        try:
            collections = self.client.get_collections().collections
            return any(c.name == self.collection_name for c in collections)
        except Exception:
            return False

    def clear_collection(self):
        """Delete all points from the collection without deleting the collection."""
        if self.collection_exists():
            # Delete and recreate is simpler than deleting all points
            self.client.delete_collection(collection_name=self.collection_name)
            self.create_collection()
            print(f"Collection {self.collection_name} cleared")
        else:
            print(f"Collection {self.collection_name} does not exist")
