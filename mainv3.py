"""
Main script for fetching and normalizing news data from multiple APIs.
This version includes data normalization for easier analysis.
"""

import json
import os
import sys

# Add parent directory to path if running from subdirectory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collector_srcs import news, media, guardian, reddit
from normalization.collector_normalized import ConcurrentAPIFetcher


def create_concurrent_tasks(fetcher):
    """Create tasks for all API sources."""
    
    tasks = [
        fetcher.add_task(
            "NewsAPI",
            news.fetch_all_articles,
            "",  # query (empty for general news)
            pages=5
        ),
        fetcher.add_task(
            "Mediastack",
            media.fetch_articles,
            limit=5,
            countries="us",
            keywords="technology"
        ),
        fetcher.add_task(
            "Guardian",
            guardian.fetch_guardian_articles,
            query="world",
            page_size=5
        ),
        fetcher.add_task(
            "Reddit_Hot",
            reddit.fetch_reddit_news,
            subreddit="worldnews",
            limit=5,
            sort="hot"
        ),
        fetcher.add_task(
            "Reddit_Top",
            reddit.fetch_reddit_news,
            subreddit="worldnews",
            limit=5,
            sort="top"
        ),
    ]
    
    return tasks


def main_normalized():
    """
    Main function that fetches and normalizes data from all sources.
    Data will be saved in a consistent format for easy analysis.
    """
    print("\n" + "="*80)
    print("NEWS AGGREGATOR - WITH NORMALIZATION")
    print("="*80 + "\n")
    
    # Initialize fetcher with normalization enabled
    fetcher = ConcurrentAPIFetcher(
        max_workers=4,
        base_dir='data',  # Creates data/raw, data/normalized, data/combined
        normalize=True     # Enable normalization
    )
    
    # Create tasks
    tasks = create_concurrent_tasks(fetcher)
    
    # Fetch all data
    results = fetcher.fetch_all(tasks, save_json=True)
    
    # Print summary
    fetcher.print_summary()
    
    # Save combined normalized file
    print("\n" + "="*80)
    print("SAVING COMBINED FILE")
    print("="*80)
    fetcher.save_combined_json()
    
    # Show some stats
    print("\n" + "="*80)
    print("QUICK STATS")
    print("="*80)
    
    all_articles = fetcher.get_all_articles_combined()
    print(f"Total articles collected: {len(all_articles)}")
    
    # Count by source
    sources_count = {}
    for article in all_articles:
        source = article.get('source_api', 'Unknown')
        sources_count[source] = sources_count.get(source, 0) + 1
    
    print("\nArticles by source:")
    for source, count in sources_count.items():
        print(f"  - {source}: {count}")
    
    print("\n" + "="*80)
    print("✨ DONE! Your normalized data is ready for analysis.")
    print("="*80 + "\n")


def main_raw():
    """
    Main function that fetches data WITHOUT normalization.
    Use this if you want to keep original API formats.
    """
    print("\n" + "="*80)
    print("NEWS AGGREGATOR - RAW DATA MODE")
    print("="*80 + "\n")
    
    # Initialize fetcher with normalization disabled
    fetcher = ConcurrentAPIFetcher(
        max_workers=4,
        base_dir='data',
        normalize=False  # Disable normalization
    )
    
    # Create tasks
    tasks = create_concurrent_tasks(fetcher)
    
    # Fetch all data
    results = fetcher.fetch_all(tasks, save_json=True)
    
    # Print summary
    fetcher.print_summary()
    
    # Save combined file
    fetcher.save_combined_json()
    
    print("\n✨ Done!")


if __name__ == "__main__":
    # Run with normalization by default
    # Change to main_raw() if you want raw API formats
    main_normalized()