from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from collections import defaultdict
import json
from datetime import datetime

from appScheduler import start_scheduler, shutdown_scheduler
from schedulerPipeline import run_news_update_pipeline




# LOAD ENV

load_dotenv()


# APP

app = FastAPI()


# VECTOR DB

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

db = Chroma(
    persist_directory="db/chroma_db",
    embedding_function=embeddings
)

@app.on_event("startup")
async def startup_event():
    start_scheduler(vectorstore=db)

@app.on_event("shutdown")
async def shutdown_event():
    shutdown_scheduler()


@app.get("/run-news-update")
async def run_news_update_manually():
    articles = await run_news_update_pipeline(vectorstore=db)

    return {
        "message": "News update pipeline completed",
        "articles_collected": len(articles)
    }


# CORS 

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# MEMORY

chat_history = defaultdict(list)




# LLM

model = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
    max_tokens=600
)


# REQUEST MODEL

class QueryRequest(BaseModel):
    session_id: str
    question: str

def to_timestamp(date_str: str):
    return datetime.strptime(date_str, "%Y-%m-%d").timestamp()


# UTIL: DATE CONVERSION

def to_timestamp(date_str: str):
    return datetime.strptime(date_str, "%Y-%m-%d").timestamp()


# QUERY REWRITE 

def rewrite_query(question: str):
    return model.invoke([
        SystemMessage(content="Convert the question into a concise search query."),
        HumanMessage(content=question)
    ]).content.strip()



# DATE EXTRACTION 

def extract_date_range(question: str):
    response = model.invoke([
        SystemMessage(content="""
Extract date range from the question.

Return JSON:
{"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}

If none:
{"start": null, "end": null}
"""),
        HumanMessage(content=question)
    ]).content.strip()

    try:
        data = json.loads(response)
        return data.get("start"), data.get("end")
    except:
        return None, None



# DETECT RECENCY INTENT

def wants_latest(question: str):
    keywords = ["latest", "recent", "today", "breaking", "new"]
    return any(k in question.lower() for k in keywords)



# RETRIEVER

def get_retriever(start=None, end=None):
    kwargs = {
        "k": 5,
        "fetch_k": 50
    }

    if start and end:
        kwargs["filter"] = {
            "$and": [
                {"date": {"$gte": start}},
                {"date": {"$lte": end}}
            ]
        }

    return db.as_retriever(
        search_type="mmr",
        search_kwargs=kwargs
    )



# FORMAT DOCS

def format_docs(docs):
    return "\n\n".join(
        f"Date: {d.metadata.get('date')}\n"
        f"URL: {d.metadata.get('url')}\n"
        f"{d.page_content}"
        for d in docs
    )



# MAIN ENDPOINT

@app.post("/ask")
def ask(req: QueryRequest):

    session_id = req.session_id
    question = req.question

    chat_history[session_id].append(f"User: {question}")


    # 1. TIME UNDERSTANDING

    start, end = extract_date_range(question)
    
    # convert to timestamps
    if start and end:
        try:
            start = to_timestamp(start)
            end = to_timestamp(end)
        except:
            start, end = None, None
    


    # 2. RETRIEVAL (SINGLE PASS ONLY)

    retriever = get_retriever(start, end)
    query = rewrite_query(question)
    docs = retriever.invoke(query)

    # fallback if date filter fails
    if not docs and start and end:
        retriever = get_retriever()
        docs = retriever.invoke(query)

   
    # 3. CONTEXT BUILDING
  
    context = format_docs(docs)
    history = "\n".join(chat_history[session_id][-6:])

    prompt = f"""
You must use ALL relevant documents.
Do not rely on a single source.

If multiple sources mention different details, combine them.

Cite multiple URLs where applicable.

CHAT HISTORY:
{history}

QUESTION:
{question}

DOCUMENTS:
{context}

Answer using ALL relevant sources.
"""

    messages = [
        SystemMessage(content="You are a helpful assistant."),
        HumanMessage(content=prompt)
    ]

 
    # STREAM RESPONSE

    def stream():
        full = ""

        for chunk in model.stream(messages):
            if chunk.content:
                full += chunk.content
                yield chunk.content

        chat_history[session_id].append(f"Assistant: {full}")

    return StreamingResponse(stream(), media_type="text/plain")