import os
import requests
from dotenv import load_dotenv
import config.settings
import time

load_dotenv()
media_api = config.settings.MEDIASTACK_KEY
base_url = config.settings.MEDIASTACK_BASE_URL

def fetch_articles(limit=5, countries="us", keywords=None):
    """
    Fetches latest articles from Mediastack API.
    """
    params = {
        "access_key": media_api,
        "countries": countries,      # comma-separated list, e.g., 'us,gb'
        "languages": "en",
        "limit": limit,              # number of articles to return
        "sort": "published_desc"     # newest first
    }

    if keywords:
        params["keywords"] = keywords

    print(f"Fetching latest {limit} articles from Mediastack...")

    response = requests.get(base_url, params=params)
    data = response.json()

    # Handle API errors gracefully
    if "error" in data:
        print(f"Error: {data['error'].get('message', 'Unknown error')}")
        return []

    articles = data.get("data", [])
    return articles


def display_articles(articles):
    """
    Displays article metadata in a clean format.
    """
    print(f"\nTotal articles fetched: {len(articles)}\n")
    for i, article in enumerate(articles, start=1):
        print(f"   TITLE: {i}. {article['title']}")
        print(f"   Source: {article.get('source', 'N/A')}")
        print(f"   Author: {article.get('author', 'N/A')}")
        print(f"   URL: {article.get('url', 'N/A')}")
        print(f"   Published: {article.get('published_at', 'N/A')}")
        print(f"   Description: {article.get('description', 'No description')}")
        print("-" * 80)
