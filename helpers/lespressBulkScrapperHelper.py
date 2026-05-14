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

base_url_lexpress = "https://lexpress.mu"



def setup_logger(name: str):
    logging.basicConfig(level=logging.INFO)
    return logging.getLogger(name)



async def run_links_scraper(endpoint):
    logger = setup_logger("link_scraper")

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(endpoint)

        try:
            lexpress = LExpress(browser, logger=logger)

            links = await lexpress.scrape_links(file_path="lexpressUrls.txt", pages=20)

            saved_links = lexpress.save_links(links, filename="lexpressLinks.txt")

            print(len(saved_links))

            for i, link in enumerate(saved_links, start=1):
                print(f"{i}. {link}")

            return saved_links

        finally:
            await browser.close()

async def run_article_scraper(endpoint, urls, base_url_lexpress):
    logger = setup_logger("article_scraper")

    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(endpoint)

        try:
            scraper = ArticleScraper(browser, base_url=base_url_lexpress, logger=logger)
            await scraper.scrape(urls)  # ✅ now accepts list
        finally:
            await browser.close()




async def main():
    driver = await cdp_driver.start_async()
    endpoint_url = driver.get_endpoint_url()




    try:
        with open("lexpressLinks.txt", "r", encoding="utf-8") as f:
            links = [line.strip() for line in f if line.strip()]

        await run_article_scraper(endpoint_url, links , base_url_lexpress)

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