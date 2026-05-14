import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
import re
import os

from models import Article

class ArticleScraper:

    def __init__(self, browser, base_url, logger=None):
        self.browser = browser
        self.logger = logger
        self.base_url = base_url

    def log(self, message: str):
        if self.logger:
            self.logger.info(message)
        else:
            print(message)

    def scrape_lexpress(self, soup: BeautifulSoup, url) -> dict:
        elements = soup.find_all(["h2", "p"])
        date_span = soup.find("span", class_="text-sm uppercase")
        raw_date = date_span.get_text(strip=True) if date_span else ""
        
        formatted_date = self.parse_french_date(raw_date)

        data = {
            "title": elements[3].get_text(strip=True) if len(elements) > 3 else "",
            "date": formatted_date,
            "url": url,
            "content": [],       
        }

        start_index = 11
        for i in range(start_index, len(elements)):
            text = elements[i].get_text(strip=True)
            if not text:
                continue
            if text.lower().startswith("publicité"):
                break
            data["content"].append(text)

        return data

    def scrape_defi(self, soup: BeautifulSoup, url) -> dict:
        # Title
        title_tag = soup.find("h1")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Date (raw)
        date_container = soup.find("div", class_="published-date")
        raw_date = date_container.get_text(strip=True) if date_container else ""

        # Normalize date
        months = {
            "janvier": "01", "février": "02", "mars": "03",
            "avril": "04", "mai": "05", "juin": "06",
            "juillet": "07", "août": "08", "septembre": "09",
            "octobre": "10", "novembre": "11", "décembre": "12"
        }

        date = ""
        if raw_date:
            # Remove "Publié le:" and time part
            cleaned = re.sub(r"Publié le:|\s+à.*", "", raw_date).strip()

            try:
                day, month_fr, year = cleaned.split()
                month = months.get(month_fr.lower(), "01")
                date = f"{year}-{month}-{day.zfill(2)}"
            except Exception:
                date = cleaned  # fallback if parsing fails

        # Content
        content = [p.get_text(strip=True)
                   for p in soup.select("div.paragraph p")
                   if p.get_text(strip=True)]

        data = {
            "title": title,
            "date": date,
            "url": url,
            "content": content,
            
      }

        return data

    async def scrape(self, urls: list[str]) -> list[dict]:
        results = []
        site_type = None  # Track which site we are scraping

        for u in urls:
            # Determine base URL
            if "lexpress.mu" in u:
                base_url = self.base_url
                site_type = "lexpress"
            elif "defimedia.info" in u:
                base_url = self.base_url
                site_type = "defi"
            else:
                raise ValueError(f"Unsupported website: {u}")

            u = urljoin(base_url, u)
            # self.log(f"Scraping URL: {u}")

            page = await self.browser.new_page()
            try:
                await page.goto(u, wait_until="domcontentloaded", timeout=60000)
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")

                if "lexpress.mu" in u:
                    data = self.scrape_lexpress(soup, u)
                elif "defimedia.info" in u:
                    data = self.scrape_defi(soup, u)

                # self.log("Scraping completed")
                # print(json.dumps(data, indent=4, ensure_ascii=False))
                results.append(data)
                

            finally:
                await page.close()

        #  Save results using method with dynamic filenames
        # if site_type == "lexpress":
        #     self.save_articles(results, json_file="lexpressArticles.json", txt_file="lexpressArticles.txt")
        # elif site_type == "defi":
        #     self.save_articles(results, json_file="defiArticles.json", txt_file="defiArticles.txt")

        return results[0] if len(results) == 1 else results
       

                
    def save_articles(self, results: list[dict], json_file="articles.json", txt_file="articles.txt"):

    # JSON SAFE APPEND 
     if os.path.exists(json_file):
        with open(json_file, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []
     else:
        existing = []

     existing.extend(results)

     with open(json_file, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=4)

    # TXT APPEND 
     with open(txt_file, "a", encoding="utf-8") as f:
        for article in results:
            f.write(f"Title: {article.get('title', '')}\n")
            f.write(f"Url: {article.get('url', '')}\n")
            f.write(f"Date: {article.get('date', '')}\n\n")
            f.write("Content:\n")

            for paragraph in article.get("content", []):
                f.write(paragraph + "\n")

            f.write("\n" + "-" * 80 + "\n\n")          
            
         
        
    def parse_french_date(self, raw_date: str) -> str:
        """Convert a French date like '26 mars 2026' to 'YYYY-MM-DD'."""
        months = {
            "janvier": "01", "février": "02", "mars": "03",
            "avril": "04", "mai": "05", "juin": "06",
            "juillet": "07", "août": "08", "septembre": "09",
            "octobre": "10", "novembre": "11", "décembre": "12"
        }

        # Remove "Publié le:" if present, and remove time
        cleaned = re.sub(r"Publié le:|\s+à.*", "", raw_date).strip()

        try:
            day, month_fr, year = cleaned.split()
            month = months.get(month_fr.lower(), "01")
            return f"{year}-{month}-{day.zfill(2)}"
        except Exception:
            return cleaned