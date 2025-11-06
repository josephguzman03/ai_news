import os
import requests
from dotenv import load_dotenv
import config.settings
import time

load_dotenv()

guard_api = config.settings.GUARDIAN_KEY
base_url = config.settings.GUARDIAN_BASE_URL


def fetch_guardian_articles(query=None, page_size=5, section=None, order_by="newest"):
    """
    Fetches articles from The Guardian Open Platform API.
    """
    params = {
        "api-key": guard_api,
        "page-size": page_size,   # number of articles to return
        "order-by": order_by,     # 'newest', 'oldest', 'relevance'
        "show-fields": "headline,trailText,byline,short-url",
    }

    if query:
        params["q"] = query
    if section:
        params["section"] = section

    print(f"Fetching latest {page_size} articles from The Guardian...")

    response = requests.get(base_url, params=params)
    data = response.json()

    if response.status_code != 200:
        print(f"Error {response.status_code}: {data.get('message', '')}")
        return []

    results = data.get("response", {}).get("results", [])
    return results


def display_articles(articles):
    """
    Displays Guardian article metadata cleanly.
    """
    print(f"\nTotal articles fetched: {len(articles)}\n")
    for i, article in enumerate(articles, start=1):
        fields = article.get("fields", {})
        print(f"   TITLE: {i}. {fields.get('headline', article.get('webTitle'))}")
        print(f"   Section: {article.get('sectionName', 'N/A')}")
        print(f"   Author: {fields.get('byline', 'N/A')}")
        print(f"   URL: {article.get('webUrl', 'N/A')}")
        print(f"   Published: {article.get('webPublicationDate', 'N/A')}")
        print(f"   Summary: {fields.get('trailText', 'No summary available')}")
        print("-" * 80)

