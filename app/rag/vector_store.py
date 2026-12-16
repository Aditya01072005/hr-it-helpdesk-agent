import os
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from dotenv import load_dotenv

from app.rag.document_loader import load_policy_documents

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

CHROMA_PATH = ROOT / os.getenv(
    "CHROMA_PATH", "data/vector_store"
)

COLLECTION_NAME = "hr_it_policies"


def get_collection():
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=DefaultEmbeddingFunction(),
        metadata={"hnsw:space": "cosine"}
    )

    return collection


def ingest_documents():
    documents = load_policy_documents()

    if not documents:
        raise ValueError("No policy documents found.")

    collection = get_collection()

    collection.upsert(
        ids=[doc["id"] for doc in documents],
        documents=[doc["text"] for doc in documents],
        metadatas=[doc["metadata"] for doc in documents]
    )

    print("Embedding generation successful")
    print("Collection:", COLLECTION_NAME)
    print("Chunks processed:", len(documents))
    print("Stored vectors:", collection.count())
    print("Storage path:", CHROMA_PATH)


if __name__ == "__main__":
    ingest_documents()