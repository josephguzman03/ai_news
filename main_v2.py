import json
import os
from collector_srcs import news, media, guardian, reddit
from config import settings
from collector import ConcurrentAPIFetcher, create_concurrent_tasks

def main_concurrent():
    print("\n" + "="*80)
    print("CONCURRENT FETCHING (NEW METHOD)")
    print("="*80 + "\n")
    
    # Create the concurrent fetcher and tasks
    fetcher, tasks = create_concurrent_tasks(news, media, guardian, reddit)
    
    # Execute all API calls concurrently
    results = fetcher.fetch_all(tasks)
    
    # Display summary
    fetcher.print_summary()
    
    # Display results from each source
    print("\n" + "="*80)
    print("DISPLAYING RESULTS")
    print("="*80 + "\n")
    
    # NewsAPI results
    newsapi_data = fetcher.get_result("NewsAPI")
    if newsapi_data:
        print("\n📰 NewsAPI Results:")
        print("-" * 80)
        news.display_articles(newsapi_data)
    
    # Mediastack results
    mediastack_data = fetcher.get_result("Mediastack")
    if mediastack_data:
        print("\n📰 Mediastack Results:")
        print("-" * 80)
        media.display_articles(mediastack_data)
    
    # Guardian results
    guardian_data = fetcher.get_result("Guardian")
    if guardian_data:
        print("\n📰 Guardian Results:")
        print("-" * 80)
        guardian.display_articles(guardian_data)
    
    # Reddit Hot results
    reddit_hot_data = fetcher.get_result("Reddit_Hot")
    if reddit_hot_data:
        print("\n📰 Reddit Hot Posts:")
        print("-" * 80)
        for i, a in enumerate(reddit_hot_data, start=1):
            print(f"{i}. {a['title']}")
            print(f"   {a['url']}")
            print(f"   ⬆️ {a['score']} upvotes, 💬 {a['comments']} comments\n")
    
    # Reddit Top results
    reddit_top_data = fetcher.get_result("Reddit_Top")
    if reddit_top_data:
        print("\n📰 Reddit Top Posts:")
        print("-" * 80)
        reddit.display_articles(reddit_top_data)

if __name__ == "__main__":
    main_concurrent()
