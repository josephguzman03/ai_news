import os
import requests
from dotenv import load_dotenv
import config.settings
import time

load_dotenv()
news_api = config.settings.NEWSAPI_KEY
base_url = config.settings.NEWSAPI_BASE_URL

def fetch_all_articles(query, pages=1):
    """
    Fetches articles from NewsAPI using the 'everything' endpoint.
    By default, grabs up to 5 pages (100 results total).
    """
    all_articles = []
    
    for page in range(1, pages + 1):
        params = {
            "q": query,
            "pageSize": 5,
            "page": page,
            "language": "en",
            "sortBy": "publishedAt",
            "apiKey": news_api
        }
        
        response = requests.get(base_url, params=params)
        data = response.json()

        if response.status_code != 200:
            print(f"Error {response.status_code}: {data.get('message', '')}")
            break

        articles = data.get("articles", [])
        if not articles:
            break

        all_articles.extend(articles)
        print(f"Retrieved page {page} ({len(articles)} articles)")
        time.sleep(1)  # avoid hitting API rate limits

    return all_articles

def display_articles(articles):
    """
    Displays article metadata in a clean format.
    """
    print(f"\nTotal articles fetched: {len(articles)}\n")
    for i, article in enumerate(articles, start=1):
        print(f"   Title: {i}. {article['title']}")
        print(f"   Source: {article['source']['name']}")
        print(f"   Author: {article.get('author', 'N/A')}")
        print(f"   URL: {article['url']}")
        print(f"   Published: {article['publishedAt']}")
        print(f"   Description: {article.get('description', 'No description')}")
        print("-" * 80)

