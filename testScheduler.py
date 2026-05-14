import asyncio
from dotenv import load_dotenv

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

from schedulerPipeline import run_news_update_pipeline


load_dotenv()


# Create Chroma instance for testing
embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")

vectorstore = Chroma(
    persist_directory="db/chroma_db",
    embedding_function=embedding_model
)


async def scheduled_job():
    print("Running scheduled job...")

    articles = await run_news_update_pipeline(vectorstore=vectorstore)

    print(f"Collected {len(articles)} articles")


async def main():
    scheduler = AsyncIOScheduler(timezone="Indian/Mauritius")

    # Testing: run every 300 seconds
    scheduler.add_job(
        scheduled_job,
        "interval",
        seconds=300,
        id="test_news_update_job",
        replace_existing=True,
    )

    scheduler.start()

    print("Scheduler started...")

    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        print("Scheduler stopped.")


if __name__ == "__main__":
    asyncio.run(main())