from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
import os
import logging

logger = logging.getLogger(__name__)

# Use in-memory for local dev by default, or connect to a URL if provided
QDRANT_URL = os.getenv("QDRANT_URL", ":memory:")
EMBEDDING_SIZE = 768 # text-embedding-004 size

class QdrantManager:
    _client = None

    @classmethod
    def get_client(cls) -> QdrantClient:
        if cls._client is None:
            if QDRANT_URL == ":memory:":
                cls._client = QdrantClient(location=":memory:")
            else:
                cls._client = QdrantClient(url=QDRANT_URL)
            cls.ensure_collections()
        return cls._client

    @classmethod
    def ensure_collections(cls):
        client = cls._client
        collections = [c.name for c in client.get_collections().collections]
        
        if "resume_chunks" not in collections:
            logger.info("Creating Qdrant collection: resume_chunks")
            client.create_collection(
                collection_name="resume_chunks",
                vectors_config=VectorParams(size=EMBEDDING_SIZE, distance=Distance.COSINE),
            )
            
        if "company_evidence" not in collections:
            logger.info("Creating Qdrant collection: company_evidence")
            client.create_collection(
                collection_name="company_evidence",
                vectors_config=VectorParams(size=EMBEDDING_SIZE, distance=Distance.COSINE),
            )
            
    @classmethod
    def drop_collection(cls, name: str):
        if cls._client:
            cls._client.delete_collection(collection_name=name)

def get_qdrant_client() -> QdrantClient:
    return QdrantManager.get_client()
