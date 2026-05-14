import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import os
import json
from dotenv import load_dotenv

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
import shutil

load_dotenv()


def load_json_documents(json_path="defiArticles.json"):
    print(f"Loading JSON from {json_path}...")

    if not os.path.exists(json_path):
        raise FileNotFoundError(f"{json_path} not found")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    documents = []

    for item in data:
        title = item.get("title", "")
        date = item.get("date", "")
        url = item.get("url", "")
        content_list = item.get("content", [])

        joined_content = "\n\n".join(content_list)

        full_text = f"""TITLE: {title}
DATE: {date}
URL: {url}

{joined_content}
"""

        documents.append(
            Document(
                page_content=full_text,
                metadata={
                    "title": title,
                    "date": date,
                    "url": url
                }
            )
        )

    print(f"Loaded {len(documents)} articles")
    return documents


def split_documents(documents):
    print("Splitting documents using RecursiveCharacterTextSplitter...")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunks = text_splitter.split_documents(documents)

    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i

    print(f"Created {len(chunks)} chunks")
    return chunks


def add_in_batches(vectorstore, chunks, ids, batch_size=4000):
    for i in range(0, len(chunks), batch_size):
        batch_chunks = chunks[i:i + batch_size]
        batch_ids = ids[i:i + batch_size]

        print(f"Inserting batch {i} → {i + len(batch_chunks)}")
        vectorstore.add_documents(batch_chunks, ids=batch_ids)




def main():
    load_dotenv()

    persist_directory = "db/chroma_db"

    embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")

    vectorstore = Chroma(
        persist_directory=persist_directory,
        embedding_function=embedding_model
    )

    print("Total chunks in DB:", vectorstore._collection.count())


if __name__ == "__main__":
    main()



# if __name__ == "__main__":
#     main()

# def main():
#     print("=== VECTOR DB CLEANER ===")

#     load_dotenv()

#     persist_directory = "db/chroma_db"

#     if os.path.exists(persist_directory):
#         print("Deleting existing vector database...")
#         shutil.rmtree(persist_directory)
#         print("Vector database deleted successfully")
#     else:
#         print("ℹNo existing vector database found")

#     print( Ready for fresh ingestion")


# if __name__ == "__main__":
#     main()