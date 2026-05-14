from database import Session
from models import Article

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings


def main():
  
    # PostgreSQL count

    session = Session()

    try:
        pg_count = session.query(Article).count()
        print(f"PostgreSQL Articles Count: {pg_count}")
    finally:
        session.close()

    # Vector DB count (Chroma)

    embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")

    vectorstore = Chroma(
        persist_directory="db/chroma_db",
        embedding_function=embedding_model
    )

    vector_count = vectorstore._collection.count()
    print(f"Vector DB (Chroma) Chunk Count: {vector_count}")


if __name__ == "__main__":
    main()