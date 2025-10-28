import json
import os
from models.article import fetch_top_headlines
from summarizer import summarize

CACHE_FILE = "data/read_articles.json"

def load_read_articles():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_read_articles(read_urls):
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    with open(CACHE_FILE, "w") as f:
        json.dump(list(read_urls), f, indent=2)

def main():
    all_articles = fetch_top_headlines()
    read_articles = load_read_articles()

    # Example: summarize one unread business article
    if "business" in all_articles:
        for article in all_articles["business"]:
            if article["url"] not in read_articles and article["content"]:
                print(f"\n📰 {article['title']}")
                print(f"Source: {article['source']}\n")
                summary = summarize(article["content"])
                print("Summary:\n", summary)
                
                # Mark as read
                read_articles.add(article["url"])
                save_read_articles(read_articles)
                break
        else:
            print("No new unread business articles.")
    else:
        print("No business articles found.")

if __name__ == "__main__":
    main()
