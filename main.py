'''
This calls the API sequentially 
'''

import json
import os
from collector_srcs import news, media, guardian, reddit
from config import settings


def main(): 
    #newsAPI
    print("Fetching latest news articles from NewsAPI...")
    articles = news.fetch_all_articles("", pages=5)
    news.display_articles(articles)


    #Mediastack
    articles = media.fetch_articles(limit=5, countries="us", keywords="technology")
    media.display_articles(articles)

    #Guardian
    articles = guardian.fetch_guardian_articles(query="world", page_size=5)
    guardian.display_articles(articles)

    #reddit
    articles = reddit.fetch_reddit_news(subreddit="worldnews", limit=5)
    for i, a in enumerate(articles, start=1):
        print(f"{i}. {a['title']}\n   {a['url']}\n   ⬆️ {a['score']} upvotes, 💬 {a['comments']} comments\n")

    posts = reddit.fetch_reddit_news(subreddit="worldnews", limit=5, sort="top")
    reddit.display_articles(posts)
if __name__ == "__main__":
    main()