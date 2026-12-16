import os

from app.rag.vector_store import get_collection

TOP_K = int(os.getenv("RAG_TOP_K", "4"))
MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.30"))


def retrieve_documents(query: str, top_k: int = TOP_K):
    if not query.strip():
        return []

    collection = get_collection()

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    documents = []

    for text, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        documents.append({
            "text": text,
            "score": round(1 - distance, 4),
            "source": metadata["source"],
            "policy_id": metadata["policy_id"],
            "section": metadata["section"],
            "category": metadata["category"]
        })

    return documents

def retrieve_relevant_documents(query: str):
    documents = retrieve_documents(query)

    return [
        doc for doc in documents
        if doc["score"] >= MIN_SCORE
    ]

if __name__ == "__main__":
    
    queries = [
        "How many annual leaves do employees get?",
        "How can I reset my password?",
        "Can I work from home?",
        "When can I replace my laptop?",
        "What is the maternity leave policy?",
        "Who won the cricket world cup?"
    ]

    for query in queries:
        print(f"\nQuestion: {query}")
        print("-" * 60)

        results = retrieve_documents(query, top_k=3)

        for result in results:
            print(
                f"Score: {result['score']} | "
                f"{result['source']} | "
                f"{result['section']}"
            )