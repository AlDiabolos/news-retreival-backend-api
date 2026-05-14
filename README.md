# 📰 News Retrieval Chatbot – Backend API

## 📌 Description

This backend service powers a **News Retrieval Chatbot** designed to provide relevant and summarised news articles from Mauritius using **AI-based semantic search (Retrieval-Augmented Generation – RAG)**.

The system collects news articles through web scraping, processes and stores them in a vector database, and retrieves the most relevant content based on user queries before generating responses using a Large Language Model (LLM).

---

## 🚀 Features

- 🔍 Semantic search using embeddings
- 🤖 Retrieval-Augmented Generation (RAG)
- 🌐 Web scraping of Mauritius news sources
- 🧠 Context-aware response generation
- 🗂️ Vector database storage (Chroma)
- 🕒 Scheduled scraping with APScheduler
- ⚡ FastAPI REST API endpoint

---

## 🏗️ Architecture Overview

The system follows a modular pipeline:

1. Scraper collects news articles
2. Data is cleaned and chunked
3. Embeddings are generated
4. Chunks are stored in Chroma vector database
5. User query is converted into an embedding
6. Top-k relevant chunks are retrieved
7. LLM generates the final response

---

## 🛠️ Tech Stack

- Python
- FastAPI
- LangChain
- OpenAI (Embeddings + LLM)
- Chroma (Vector Database)
- PostgreSQL (Structured storage)
- APScheduler (Task scheduling)
- Playwright / Selenium / BeautifulSoup (Web scraping)

---

## 📂 Project Structure

```
backend/
│
├── api/
│   └── retrievalPipelineApi.py          # FastAPI endpoints
│
├── ingestion/
│   ├── databaseIngestionHelper.py      # JSON → PostgreSQL
│   └── vectorDBIngestionHelper.py      # Chunking + embeddings
│
├── retrieval/
│   └── retrievalPipeline.py            # RAG pipeline logic
│
├── scraper/
│   ├── lexpress.py
│   ├── defi.py
│   └── articleScraper.py
│
├── scheduler/
│   ├── schedulerPipeline.py            # APScheduler jobs
│   ├── appScheduler.py
│   └── testScheduler.py
│
├── database/
│   ├── database.py                    # DB connection
│   ├── dbManager.py
│   └── models.py                     # ORM models
│
├── db/
│   └── chroma_db/                    # Vector DB persistence
│
├── .env.example
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/AlDiabolos/news-retreival-backend-api.git
cd backend
```

---

### 2. Create a virtual environment

```bash
python -m venv venv
venv\Scripts\activate   # Windows
```

---

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Install Playwright browsers

```bash
playwright install
```

---

### 5. Configure environment variables

Create a `.env` file based on `.env.example`:

```env
OPENAI_API_KEY=your_api_key_here
DATABASE_URL=postgresql+psycopg2://postgres@localhost:5432/newsdb
```

---

## ▶️ Running the Application

Start the FastAPI server:

```bash
uvicorn api.retrievalPipelineApi:app --reload
```

API will be available at:

```
http://127.0.0.1:8000
```

---

## 📡 API Endpoint

### POST /ask

**Description:** Submit a query to the chatbot.

**Request Body:**

```json
{
  "query": "What is the latest news about Air Mauritius?"
}
```

**Response:**

```json
{
  "answer": "Air Mauritius recently announced..."
}
```

---

## 🕒 Scheduler (Automatic Scraping)

- Uses APScheduler to run scraping jobs daily
- Prevents duplicate ingestion by checking URLs
- Automatically updates the vector database with new articles

---

## 📊 Performance

- Dataset size: ~4000+ articles
- Retrieval time: < 300 ms
- Response generation time: ~10–14 seconds

---

## ⚠️ Limitations

- May return outdated results without strict date filtering
- Limited reasoning for aggregation-type queries
- Dependent on the quality and consistency of scraped data

---

## 🔮 Future Improvements

- Implement time-aware retrieval filtering
- Add hybrid search (keyword + semantic)
- Improve aggregation and reasoning capabilities
- Deploy using Docker and cloud infrastructure

---

## 👤 Author

Ratish Jhugroo

---

## 📜 License

This project is developed for academic purposes (Final Year Project).
