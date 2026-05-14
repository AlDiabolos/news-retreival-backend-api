import json
import time
import re
from deep_translator import GoogleTranslator
from concurrent.futures import ThreadPoolExecutor, as_completed
from multiprocessing import cpu_count

SEPARATOR = "<<<SPLIT>>>"
CHECKPOINT_FILE = "checkpoint.json"
OUTPUT_FILE = "defiArticles_en.json"



# CLEANING

def clean(text):
    if not text:
        return ""
    text = re.sub(r"<.*?>", "", text)
    text = text.replace("«", '"').replace("»", '"')
    return text.strip()



# TRANSLATION CORE

def translate_text(text, retries=3):
    text = clean(text)

    if not text:
        return text

    for i in range(retries):
        try:
            translator = GoogleTranslator(source="fr", target="en")
            result = translator.translate(text)

            if result and result.strip() != text.strip():
                return result

        except Exception:
            time.sleep(1 + i)

    return text



# BATCH TRANSLATION

def batch_translate(paragraphs):
    if not paragraphs:
        return []

    cleaned = [clean(p) for p in paragraphs]

    wrapped = [f"[P]{p}[/P]" for p in cleaned]
    joined = SEPARATOR.join(wrapped)

    translated = translate_text(joined)

    parts = translated.split(SEPARATOR)

    if len(parts) != len(paragraphs):
        return [translate_text(p) for p in paragraphs]

    return [re.sub(r"\[/?P\]", "", p).strip() for p in parts]



# ARTICLE PROCESS

def translate_article(article):
    return {
        "title": translate_text(article.get("title", "")),
        "date": article.get("date"),
        "url": article.get("url"),
        "content": batch_translate(article.get("content", []))
    }



# MAIN PIPELINE (THREADING)

def main():
    with open("defiArticlesBackup.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    output = [None] * len(data)

    workers = min(20, cpu_count() * 2)  # safe threading limit

    print(f"Using {workers} threads...")

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(translate_article, article): i
            for i, article in enumerate(data)
        }

        for i, future in enumerate(as_completed(futures)):
            idx = futures[future]
            try:
                output[idx] = future.result()
            except Exception as e:
                print(f"Error on article {idx}: {e}")
                output[idx] = data[idx]

            if i % 50 == 0:
                print(f"Progress: {i}/{len(data)}")

    # save result
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=4)

    print("Done!")


if __name__ == "__main__":
    main()