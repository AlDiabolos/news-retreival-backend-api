import json
import re
import requests
from tqdm import tqdm

OLLAMA_URL = "http://localhost:11434/api/generate"

MODEL = "mistral"
SEPARATOR = "<<<SPLIT>>>"


def clean(text):
    text = re.sub(r"<.*?>", "", text)
    return text.replace("«", '"').replace("»", '"')


def ollama_translate(text):
    prompt = f"""
You are a professional translator.

Translate the text to English.

IMPORTANT RULES:
- Preserve meaning exactly
- Keep order of content
- Do NOT add explanations
- Return ONLY the translated text

TEXT:
{text}
"""

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False
    }

    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=120)
        return r.json()["response"].strip()
    except Exception as e:
        print("Ollama error:", e)
        return text


def batch_translate(paragraphs):
    paragraphs = [clean(p) for p in paragraphs]

    joined = SEPARATOR.join(paragraphs)

    translated = ollama_translate(joined)

    parts = translated.split(SEPARATOR)

    if len(parts) != len(paragraphs):
        return paragraphs  # fallback safety

    return parts


def translate_article(article):
    return {
        "title": ollama_translate(clean(article.get("title", ""))),
        "date": article.get("date"),
        "url": article.get("url"),
        "content": batch_translate(article.get("content", []))
    }


def main():
    with open("defiArticlesBackup.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    output = []

    #  SINGLE THREADED LOOP
    for i, article in enumerate(tqdm(data)):
        output.append(translate_article(article))

    with open("defiArticles_en_ollama.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=4)

    print("Done!")


if __name__ == "__main__":
    main()