import os
import requests
from dotenv import load_dotenv
import config.settings

load_dotenv()
news_api = config.settings.NEWSAPI_KEY

def fetch_top_headlines():
    categories = {
        "world": "general",
        "business": "business",
        "health": "health",
        "sports": "sports",
        "tech": "technology"
    }

    base_url = "https://newsapi.org/v2/top-headlines"
    country = "us"
    all_articles = {}

    for cat_name, cat_param in categories.items():
        url = f"{base_url}?country={country}&category={cat_param}&pageSize=5&apiKey={news_api}"
        response = requests.get(url)

        if response.status_code == 200:
            data = response.json()
            articles = data.get("articles", [])[:5]

            simplified = [
                {
                    "title": a.get("title"),
                    "source": a.get("source", {}).get("name"),
                    "url": a.get("url"),
                    "publishedAt": a.get("publishedAt"),
                    "description": a.get("description"),
                    "content": a.get("content"),
                }
                for a in articles
            ]

            all_articles[cat_name] = simplified
        else:
            print(f"Failed to fetch {cat_name}: {response.status_code}")
    
    return all_articles
