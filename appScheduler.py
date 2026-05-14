import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from schedulerPipeline import run_news_update_pipeline

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="Indian/Mauritius")


async def scheduled_news_update(vectorstore=None):
    try:
        logger.info("Scheduled news update started")

        articles = await run_news_update_pipeline(vectorstore=vectorstore)

        logger.info(
            f"Scheduled news update completed. Articles collected: {len(articles)}"
        )

    except Exception as e:
        logger.exception(f"Scheduled news update failed: {e}")


def start_scheduler(vectorstore=None):
    scheduler.add_job(
        scheduled_news_update,
        trigger=CronTrigger(hour=2, minute=0),
        id="daily_news_update_job",
        replace_existing=True,
        kwargs={"vectorstore": vectorstore},
    )

    scheduler.start()
    logger.info("APScheduler started")


def shutdown_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        logger.info("APScheduler stopped")