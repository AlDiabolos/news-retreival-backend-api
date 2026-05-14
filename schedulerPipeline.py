from database import Session
from models import Article

import logging
import asyncio
from playwright.async_api import async_playwright
from seleniumbase import cdp_driver
from articleScrapper import ArticleScraper
from lexpress import LExpress
from defi import Defi

from datetime import datetime
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

base_url_lexpress = "https://lexpress.mu"
file_path_lexpress = r"C:\Users\Ratish\PythonProjects\StealthyPlaywright\navigationUrls\lexpressUrls.txt"


base_url_defi = "https://defi.mu"
file_path_defi = r"C:\Users\Ratish\PythonProjects\StealthyPlaywright\navigationUrls\defiUrls.txt"

Articles = []

def setup_logger(name: str):
    logging.basicConfig(level=logging.INFO)
    return logging.getLogger(name)

def get_latest_article_urls_combined():
    session = Session()

    try:
        sources = ["lexpress", "defimedia"]

        combined_urls = []

        for substring in sources:
            latest_article = (
                session.query(Article)
                .filter(Article.date.isnot(None))
                .filter(Article.url.ilike(f"%{substring}%"))
                .order_by(Article.date.desc())
                .first()
            )

            if not latest_article:
                print(f"No latest articles found for {substring}")
                continue

            latest_date = latest_article.date

            urls = (
                session.query(Article.url)
                .filter(Article.date == latest_date)
                .filter(Article.url.ilike(f"%{substring}%"))
                .all()
            )

            source_urls = [row.url for row in urls]

            print(f"\nSource: {substring}")
            print(f"Latest date: {latest_date}")
            print(f"URLs found: {len(source_urls)}")

            combined_urls.extend(source_urls)

        # deduplicate
        combined_urls = list(dict.fromkeys(combined_urls))

        print(f"\nTotal combined URLs: {len(combined_urls)}")

        return combined_urls

    finally:
        session.close()

async def run_lexpress_scraper(browser, existing_urls, max_pages=20):
    logger = setup_logger("link_scraper")

    lexpress = LExpress(browser, logger=logger)

    existing_urls = set(existing_urls)
    new_links = []

    for page in range(1, max_pages + 1):
      
        links = await lexpress.scrape_links(
            file_path = file_path_lexpress,
            pages=page
        )

        links = list(dict.fromkeys(links))

        for link in links:
            if link in existing_urls:
                print(f"Existing URL found. Stopping scraper: {link}")
                return new_links

            if link not in new_links:
                new_links.append(link)

        print(f"New links scrapped: {len(new_links)}")

    return new_links

async def run_defi_scraper(browser, existing_urls, max_pages=9):
    logger = setup_logger("defi_link_scraper")

    defi = Defi(browser, logger=logger)

    existing_urls = set(existing_urls)
    new_links = []

    for page in range(1, max_pages + 1):
        links = await defi.scrape_links(
            file_path=file_path_defi,
            pages=page
        )

        links = list(dict.fromkeys(links))

        for link in links:
            if link in existing_urls:
                print(f"Existing Defi URL found. Stopping scraper: {link}")
                return new_links

            if link not in new_links:
                new_links.append(link)

        print(f"New Defi links scraped: {len(new_links)}")

    return new_links

async def run_article_scraper(browser, urls, base_url_lexpress):
    logger = setup_logger("article_scraper")

    scraper = ArticleScraper(browser, base_url=base_url_lexpress, logger=logger)

    scraped_articles = await scraper.scrape(urls)

    return scraped_articles

def append_articles_to_list(results: list[dict], target_list: list):
    if isinstance(results, dict):
        results = [results]

    for article in results:
        target_list.append({
            "title": article.get("title", ""),
            "url": article.get("url", ""),
            "date": article.get("date", ""),
            "content": article.get("content", [])
        })
        
def save_articles_to_postgres(articles: list[dict]):
    session = Session()

    inserted = 0
    skipped = 0

    try:
        for item in articles:
            existing = session.query(Article).filter_by(url=item.get("url")).first()

            if existing:
                skipped += 1
                continue

            try:
                date_obj = datetime.strptime(item.get("date", ""), "%Y-%m-%d").date()
            except Exception:
                date_obj = None

            content_text = "\n\n".join(item.get("content", []))

            article = Article(
                title=item.get("title", ""),
                date=date_obj,
                url=item.get("url", ""),
                content=content_text
            )

            session.add(article)
            inserted += 1

        session.commit()
        print(f"[PostgreSQL] Inserted: {inserted}, Skipped duplicates: {skipped}")

    finally:
        session.close()


def convert_articles_to_documents(articles: list[dict]):
    documents = []

    for item in articles:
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

    return documents


def split_documents(documents):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunks = text_splitter.split_documents(documents)

    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i

    return chunks


def save_articles_to_vector_db(articles: list[dict], vectorstore):
    documents = convert_articles_to_documents(articles)
    chunks = split_documents(documents)

    ids = [
        f"{chunk.metadata.get('url')}_chunk_{i}"
        for i, chunk in enumerate(chunks)
    ]

    vectorstore.add_documents(chunks, ids=ids)

    print(f"[VectorDB] Inserted chunks: {len(chunks)}")
        
async def run_news_update_pipeline(vectorstore=None):
    Articles.clear()

    existing_latest_links = get_latest_article_urls_combined()

    driver = await cdp_driver.start_async()
    endpoint_url = driver.get_endpoint_url()

    try:
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp(endpoint_url)

            try:
              
                # LEXPRESS
               
                lexpress_links = await run_lexpress_scraper(
                    browser,
                    existing_latest_links,
                    max_pages=20
                )

                if lexpress_links:
                    test_lexpress_links = lexpress_links[:10]  # 🔥 LIMIT HERE

                    print(f"Testing: scraping {len(test_lexpress_links)} LExpress articles")

                    lexpress_articles = await run_article_scraper(
                        browser,
                        test_lexpress_links,
                        base_url_lexpress
                    )

                    append_articles_to_list(lexpress_articles, Articles)
                else:
                    print("No new LExpress articles found.")

               
                # DEFI
              
                defi_links = await run_defi_scraper(
                    browser,
                    existing_latest_links,
                    max_pages=9
                )

                if defi_links:
                    test_defi_links = defi_links[:10]  # 🔥 LIMIT HERE

                    print(f"Testing: scraping {len(test_defi_links)} Defi articles")

                    defi_articles = await run_article_scraper(
                        browser,
                        test_defi_links,
                        base_url_defi
                    )

                    append_articles_to_list(defi_articles, Articles)
                else:
                    print("No new Defi articles found.")

                print(f"Total Articles Collected: {len(Articles)}")

                if Articles:
                    save_articles_to_postgres(Articles)

                    if vectorstore is not None:
                        save_articles_to_vector_db(Articles, vectorstore)

                return Articles

            finally:
                await browser.close()

    finally:
        driver.quit()


# async def main():
#     existing_latest_links = get_latest_article_urls_combined()

#     driver = await cdp_driver.start_async()
#     endpoint_url = driver.get_endpoint_url()

#     try:
#         async with async_playwright() as p:
#             browser = await p.chromium.connect_over_cdp(endpoint_url)

#             try:

#                 # LEXPRESS

#                 lexpress_links = await run_lexpress_scraper(
#                     browser,
#                     existing_latest_links,
#                     max_pages=20
#                 )

#                 print(f"\nTotal new LExpress links found: {len(lexpress_links)}")

#                 for i, link in enumerate(lexpress_links, start=1):
#                     print(f"{i}. {link}")

#                 if lexpress_links:
#                     test_lexpress_links = lexpress_links[:10]
#                     print(f"\nTesting mode: scraping only {len(test_lexpress_links)} LExpress links")

#                     lexpress_articles = await run_article_scraper(
#                         browser,
#                         test_lexpress_links,
#                         base_url_lexpress
#                     )

#                     append_articles_to_list(lexpress_articles, Articles)
#                 else:
#                     print("No new LExpress articles to scrape.")

#                 # DEFI

#                 defi_links = await run_defi_scraper(
#                     browser,
#                     existing_latest_links,
#                     max_pages=9
#                 )

#                 print(f"\nTotal new Defi links found: {len(defi_links)}")

#                 for i, link in enumerate(defi_links, start=1):
#                     print(f"{i}. {link}")

#                 if defi_links:
#                     test_defi_links = defi_links[:10]
#                     print(f"\nTesting mode: scraping only {len(test_defi_links)} Defi links")

#                     defi_articles = await run_article_scraper(
#                         browser,
#                         test_defi_links,
#                         base_url_defi
#                     )

#                     append_articles_to_list(defi_articles, Articles)
#                 else:
#                     print("No new Defi articles to scrape.")


#                 # DISPLAY ALL ARTICLES

#                 print(f"\nTotal Articles Collected: {len(Articles)}")

#                 for i, article in enumerate(Articles, start=1):
#                     print(f"\nARTICLE {i}")
#                     print(f"Title: {article.get('title', '')}")
#                     print(f"Url: {article.get('url', '')}")
#                     print(f"Date: {article.get('date', '')}")
#                     print("Content:")

#                     for paragraph in article.get("content", []):
#                         print(paragraph)

#             finally:
#                 await browser.close()

#     finally:
#         driver.quit()

# if __name__ == "__main__":
#     asyncio.run(main())