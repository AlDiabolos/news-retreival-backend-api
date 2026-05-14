import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import logging
import asyncio
from playwright.async_api import async_playwright
from seleniumbase import cdp_driver
from articleScrapper import ArticleScraper
from lexpress import LExpress
from defi import Defi




bas_url_defi = "https://defimedia.info"


def setup_logger(name: str):
    logging.basicConfig(level=logging.INFO)
    return logging.getLogger(name)



async def run_article_scraper(endpoint, urls, base_url_lexpress):
    logger = setup_logger("article_scraper")

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(endpoint)

        try:
            scraper = ArticleScraper(browser, base_url=base_url_lexpress, logger=logger)
            await scraper.scrape(urls)  # accepts list
        finally:
            await browser.close()



async def run_links_scraper(endpoint):
    logger = setup_logger("link_scraper")

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(endpoint)

        try:
            defi = Defi(browser, logger=logger)

            #  Explicitly pass file if needed 
            links = await defi.scrape_links(
                file_path="defiUrls.txt",
                pages=9
            )

            saved_links = defi.save_links(links, filename="defiLinks.txt")

            print(f"\nTotal links scraped: {len(saved_links)}\n")

            for i, link in enumerate(saved_links, start=1):
                print(f"{i}. {link}")

            return saved_links

        except Exception as e:
            logger.error(f"Error during scraping: {e}")
            raise

        finally:
            await browser.close()

async def main():
    driver = await cdp_driver.start_async()
    endpoint_url = driver.get_endpoint_url()



    try:
        with open("defiLinks.txt", "r", encoding="utf-8") as f:
            links = [line.strip() for line in f if line.strip()]

        await run_article_scraper(endpoint_url, links , bas_url_defi)

    finally:
        driver.quit()

    # try:
    #     links = await run_links_scraper(endpoint_url)
    #     print(f"Total links scraped: {len(links)}")
    #     return links
    
    # finally:
    
    #     if driver:
    #         driver.stop()


if __name__ == "__main__":
    asyncio.run(main())