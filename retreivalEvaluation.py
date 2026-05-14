from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
import time

load_dotenv()

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

db = Chroma(
    persist_directory="db/chroma_db",
    embedding_function=embeddings
)

def retrieve_documents(query: str):
    retriever = db.as_retriever(
        search_type="mmr",
        search_kwargs={
            "k": 5,
            "fetch_k": 50
        }
    )

    start_time = time.time()
    docs = retriever.invoke(query)
    retrieval_time = time.time() - start_time

    return docs, retrieval_time


def precision_at_k(relevance_flags, k=5):
    return sum(relevance_flags[:k]) / k


def recall_at_k(relevance_flags, total_relevant_docs, k=5):
    if total_relevant_docs == 0:
        return 0
    return sum(relevance_flags[:k]) / total_relevant_docs


def evaluate_query(query, relevance_flags, total_relevant_docs):
    docs, retrieval_time = retrieve_documents(query)

    print("\n==============================")
    print(f"Query: {query}")
    print(f"Retrieval Time: {retrieval_time:.3f} seconds")
    print("==============================")

    for i, doc in enumerate(docs, start=1):
        print(f"\nDocument {i}")
        print(f"Title: {doc.metadata.get('title')}")
        print(f"Date: {doc.metadata.get('date')}")
        print(f"URL: {doc.metadata.get('url')}")

    precision = precision_at_k(relevance_flags, k=5)
    recall = recall_at_k(relevance_flags, total_relevant_docs, k=5)

    print("\n--- Evaluation Metrics ---")
    print(f"Precision@5: {precision:.2f}")
    print(f"Recall@5: {recall:.2f}")

    return precision, recall, retrieval_time


if __name__ == "__main__":

    test_cases = [
        {
            "query": "latest news about Air Mauritius",
            "relevance_flags": [1, 1, 1, 0, 1],
            "total_relevant_docs": 6
        },
        {
            "query": "politics news in Mauritius",
            "relevance_flags": [1, 1, 0, 1, 0],
            "total_relevant_docs": 5
        },
        {
            "query": "infrastructure developments in Mauritius",
            "relevance_flags": [1, 1, 1, 1, 0],
            "total_relevant_docs": 6
        }
    ]

    precision_scores = []
    recall_scores = []
    retrieval_times = []

    for test in test_cases:
        precision, recall, retrieval_time = evaluate_query(
            query=test["query"],
            relevance_flags=test["relevance_flags"],
            total_relevant_docs=test["total_relevant_docs"]
        )

        precision_scores.append(precision)
        recall_scores.append(recall)
        retrieval_times.append(retrieval_time)

    print("\n==============================")
    print("OVERALL RETRIEVAL PERFORMANCE")
    print("==============================")
    print(f"Average Precision@5: {sum(precision_scores) / len(precision_scores):.2f}")
    print(f"Average Recall@5: {sum(recall_scores) / len(recall_scores):.2f}")
    print(f"Average Retrieval Time: {sum(retrieval_times) / len(retrieval_times):.3f} seconds")