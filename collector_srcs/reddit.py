import os
import praw
from dotenv import load_dotenv
import config.settings

load_dotenv()
c_id = config.settings.REDDIT_ID
c_s = config.settings.REDDIT_SCT
u_s = config.settings.REDDIT_AGENT

reddit = praw.Reddit(
    client_id=c_id,
    client_secret=c_s,
    user_agent=u_s,
)

def fetch_reddit_news(subreddit="worldnews", limit=20, sort="hot"):
    """
    Fetches posts from a subreddit.
    sort = 'hot', 'new', or 'top'
    """
    print(f"Fetching {limit} {sort} posts from r/{subreddit}...")

    sub = reddit.subreddit(subreddit)
    if sort == "new":
        posts = sub.new(limit=limit)
    elif sort == "top":
        posts = sub.top(limit=limit)
    else:
        posts = sub.hot(limit=limit)

    articles = []
    for post in posts:
        articles.append({
            "title": post.title,
            "url": post.url,
            "score": post.score,
            "comments": post.num_comments,
            "subreddit": subreddit
        })

    return articles



def display_articles(articles):
    """
    Prints results in a clean format.
    """
    print(f"\n🗞️ Total articles fetched: {len(articles)}\n")
    for i, a in enumerate(articles, start=1):
        print(f"📰 {i}. {a['title']}")
        print(f"   URL: {a['url']}")
        print(f"   ⬆️ {a['score']} upvotes | 💬 {a['comments']} comments | r/{a['subreddit']}")
        print("-" * 80)

if __name__ == "__main__":
    posts = fetch_reddit_news(subreddit="worldnews", limit=20, sort="top")
    display_articles(posts)
