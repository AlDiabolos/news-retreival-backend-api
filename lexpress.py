import asyncio
from urllib.parse import urljoin

from bs4 import BeautifulSoup


class LExpress:
    def __init__(self, browser, logger=None):
        self.browser = browser
        self.logger = logger

    async def _scrape_page(self, context, base_url, page_number, seen, all_links, semaphore):
        async with semaphore:
            page = await context.new_page()

            url = f"{base_url}?page={page_number}"

            if self.logger:
                self.logger.info(f"Scraping: {url}")
            else:
                print(f"Scraping: {url}")

            try:
                await page.goto(url)
                await page.wait_for_selector("section")

                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")

                body = soup.find("body")
                if not body:
                    return

                sections = body.find_all("section")

                if len(sections) >= 7:
                    section_7 = sections[6]


                    links = [
                        urljoin(base_url, a["href"])
                        for a in section_7.select("a[href]")
                        if a["href"].startswith("/s/")
                    ]

                    for link in links:
                        if link not in seen:
                            seen.add(link)
                            all_links.append(link)

            finally:
                await page.close()

    async def scrape_links(self, file_path: str , pages: int):
        context = await self.browser.new_context()

        # Read URLs
        with open(file_path, "r", encoding="utf-8") as f:
            base_urls = [line.strip() for line in f if line.strip()]

        all_links = []
        seen = set()

        semaphore = asyncio.Semaphore(3)  # limit concurrency 

        tasks = []

        for base_url in base_urls:
            for i in range(1, pages + 1):
                tasks.append(
                    self._scrape_page(context, base_url, i, seen, all_links, semaphore)
                )

        await asyncio.gather(*tasks)

        await context.close()

        return all_links

    def save_links(self, links, filename) -> list[str]:
        if self.logger:
            self.logger.info(f"Saving {len(links)} links to {filename}")
        else:
            print(f"Saving {len(links)} links to {filename}")

        valid_links = []

        with open(filename, "w", encoding="utf-8") as f:
            for link in links:
                # print(link)
                f.write(link + "\n")
                valid_links.append(link)

        return valid_links