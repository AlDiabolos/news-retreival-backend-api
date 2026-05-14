import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import json
from datetime import datetime
from database import Session  
from models import Article


def save_articles_from_json(file_path: str, db_session):
    """
    Load articles from JSON file and insert into DB.
    Skips duplicates based on URL.
    """

    with open(file_path, "r", encoding="utf-8") as f:
        articles = json.load(f)

    inserted = 0
    skipped = 0

    for item in articles:
        # Dedup check
        existing = db_session.query(Article).filter_by(url=item["url"]).first()
        if existing:
            skipped += 1
            continue

        # Parse date
        try:
            date_obj = datetime.strptime(item["date"], "%Y-%m-%d").date()
        except Exception:
            date_obj = None

        # Join content list
        content_text = "\n\n".join(item.get("content", []))

        article = Article(
            title=item.get("title"),
            date=date_obj,
            url=item.get("url"),
            content=content_text
        )

        db_session.add(article)
        inserted += 1

    db_session.commit()

    print(f"Inserted: {inserted}, Skipped (duplicates): {skipped}")



if __name__ == "__main__":
    

    JSON_FILE_PATH = r"C:\Users\Ratish\PythonProjects\StealthyPlaywright\lexpressArticles.json"

    session = Session()

    try:
        save_articles_from_json(JSON_FILE_PATH, session)
    finally:
        session.close()