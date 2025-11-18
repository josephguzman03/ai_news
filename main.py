import json
import os
import sys
import glob
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from collector_srcs import news, media, guardian, reddit
from normalization.collector_normalized import ConcurrentAPIFetcher
from article_extraction.article_extractor import ArticleExtractor


def create_concurrent_tasks(fetcher):
    """
    Interests: Technology, Health, Sports, Business, Internal Affairs, World News
    """
    
    tasks = []
    
    # ================================================================================
    # TECHNOLOGY
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_Technology",
        news.fetch_by_category,
        "technology",
        5
    ))
    tasks.append(fetcher.add_task(
        "Guardian_Technology",
        guardian.fetch_guardian_articles,
        section="technology",
        page_size=5
    ))
    tasks.append(fetcher.add_task(
        "Mediastack_Technology",
        media.fetch_articles,
        limit=5,
        categories="technology"
    ))
    tasks.append(fetcher.add_task(
        "Reddit_Technology",
        reddit.fetch_reddit_news,
        subreddit="technology",
        limit=5,
        sort="hot"
    ))
    
    # ================================================================================
    # HEALTH
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_Health",
        news.fetch_by_category,
        "health",
        5
    ))
    tasks.append(fetcher.add_task(
        "Guardian_Health",
        guardian.fetch_guardian_articles,
        query="health",
        page_size=5
    ))
    tasks.append(fetcher.add_task(
        "Mediastack_Health",
        media.fetch_articles,
        limit=5,
        categories="health"
    ))
    tasks.append(fetcher.add_task(
        "Reddit_Health",
        reddit.fetch_reddit_news,
        subreddit="health",
        limit=5,
        sort="hot"
    ))
    
    # ================================================================================
    # SPORTS
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_Sports",
        news.fetch_by_category,
        "sports",
        5
    ))
    tasks.append(fetcher.add_task(
        "Guardian_Sports",
        guardian.fetch_guardian_articles,
        section="sport",
        page_size=5
    ))
    tasks.append(fetcher.add_task(
        "Mediastack_Sports",
        media.fetch_articles,
        limit=5,
        categories="sports"
    ))
    tasks.append(fetcher.add_task(
        "Reddit_Sports",
        reddit.fetch_reddit_news,
        subreddit="sports",
        limit=5,
        sort="hot"
    ))
    
    # ================================================================================
    # BUSINESS
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_Business",
        news.fetch_by_category,
        "business",
        5
    ))
    tasks.append(fetcher.add_task(
        "Guardian_Business",
        guardian.fetch_guardian_articles,
        section="business",
        page_size=5
    ))
    tasks.append(fetcher.add_task(
        "Mediastack_Business",
        media.fetch_articles,
        limit=5,
        categories="business"
    ))
    tasks.append(fetcher.add_task(
        "Reddit_Business",
        reddit.fetch_reddit_news,
        subreddit="business",
        limit=5,
        sort="hot"
    ))
    
    # ================================================================================
    # INTERNAL AFFAIRS (US News)
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_InternalAffairs",
        news.fetch_breaking_news,
        country="us",
        limit=5
    ))
    tasks.append(fetcher.add_task(
        "Guardian_InternalAffairs",
        guardian.fetch_guardian_articles,
        section="us-news",
        page_size=5
    ))
    tasks.append(fetcher.add_task(
        "Mediastack_InternalAffairs",
        media.fetch_articles,
        limit=5,
        countries="us"
    ))
    tasks.append(fetcher.add_task(
        "Reddit_InternalAffairs",
        reddit.fetch_reddit_news,
        subreddit="news",
        limit=5,
        sort="hot"
    ))
    
    # ================================================================================
    # WORLD NEWS
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_WorldNews",
        news.fetch_all_articles,
        "",  # No query = general news
        pages=1
    ))
    tasks.append(fetcher.add_task(
        "Guardian_WorldNews",
        guardian.fetch_guardian_articles,
        section="world",
        page_size=5
    ))
    # Skip Mediastack for World News to conserve API calls
    tasks.append(fetcher.add_task(
        "Reddit_WorldNews",
        reddit.fetch_reddit_news,
        subreddit="worldnews",
        limit=5,
        sort="hot"
    ))
    
    # ================================================================================
    # BREAKING NEWS
    # ================================================================================
    tasks.append(fetcher.add_task(
        "NewsAPI_Breaking",
        news.fetch_breaking_news,
        limit=10
    ))
    tasks.append(fetcher.add_task(
        "Guardian_Breaking",
        guardian.fetch_guardian_articles,
        order_by="newest",
        page_size=10
    ))
    # Skip Mediastack for Breaking to conserve API calls
    tasks.append(fetcher.add_task(
        "Reddit_Breaking",
        reddit.fetch_reddit_news,
        subreddit="all",
        limit=10,
        sort="hot"
    ))
    
    return tasks


def get_todays_combined_file():
    """Find today's combined JSON file."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    combined_dir = os.path.join(base_dir, "data", "combined")
    
    # Get today's date
    today = datetime.now().strftime("%Y%m%d")
    
    # Look for today's file
    pattern = os.path.join(combined_dir, f"{today}_*_combined_all_sources.json")
    matches = glob.glob(pattern)
    
    if not matches:
        return None
    
    # Return most recent if multiple exist
    return max(matches, key=os.path.getmtime)


def extract_articles_smart(filepath):
    """
    Extract article text and add to combined JSON.
    Smart: Only extracts articles that don't already have full_text.
    
    Args:
        filepath: Path to combined JSON file
    """
    print("\n" + "="*80)
    print("ARTICLE TEXT EXTRACTION")
    print("="*80 + "\n")
    
    # Load the combined JSON
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Error loading JSON: {e}")
        return
    
    articles = data.get('articles', [])
    total = len(articles)
    
    # Check which articles need extraction
    needs_extraction = []
    already_extracted = 0
    
    for i, article in enumerate(articles):
        if article.get('full_text') and article.get('extraction_status') == 'success':
            already_extracted += 1
        else:
            needs_extraction.append(i)
    
    print(f"Total articles: {total}")
    print(f"✅ Already extracted: {already_extracted}")
    print(f"⏳ Need extraction: {len(needs_extraction)}")
    
    if len(needs_extraction) == 0:
        print(f"\n🎉 All articles already have text! Nothing to do.")
        print(f"{'='*80}\n")
        return
    
    print(f"\nExtracting {len(needs_extraction)} articles...")
    print(f"{'='*80}\n")
    
    # Initialize extractor
    extractor = ArticleExtractor(rate_limit=2.0)
    
    # Extract only articles that need it
    for idx in needs_extraction:
        article = articles[idx]
        
        print(f"\n[{idx+1}/{total}]", end='')
        
        # Extract article text
        result = extractor.extract_article(article)
        
        # Add extraction results to article
        article['full_text'] = result['full_text']
        article['word_count'] = result['word_count']
        article['extraction_method'] = result['extraction_method']
        article['extraction_status'] = result['extraction_status']
        article['extraction_timestamp'] = result['extraction_timestamp']
        
        if result.get('error_message'):
            article['extraction_error'] = result['error_message']
    
    # Update metadata
    if 'metadata' not in data:
        data['metadata'] = {}
    
    data['metadata']['extraction_completed'] = True
    data['metadata']['extraction_timestamp'] = datetime.now().isoformat()
    data['metadata']['articles_with_text'] = sum(1 for a in articles if a.get('full_text'))
    
    # Save updated JSON
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\nSaved updated JSON to: {os.path.basename(filepath)}")
    except Exception as e:
        print(f"\n❌ Error saving JSON: {e}")
        return
    
    # Print stats
    extractor.print_stats()
    
    print(f"\n✅ Extraction complete! Combined JSON updated.")
    print(f"📁 File: {filepath}")
    print(f"{'='*80}\n")


def main_normalized(extract_text=True):
    """
    Main function that fetches and normalizes data from all sources.
    Data will be saved in a consistent format for easy analysis.
    
    Args:
        extract_text: If True, automatically extract article text after collection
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
    print("✨ DONE! Your normalized data is ready.")
    print("="*80 + "\n")
    
    # Extract article text if enabled
    if extract_text:
        combined_file = get_todays_combined_file()
        if combined_file:
            extract_articles_smart(combined_file)
        else:
            print("⚠️  Could not find combined file for extraction")
    else:
        print("⏭️  Skipping article text extraction (extract_text=False)")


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
    # Run with normalization and extraction by default
    main_normalized(extract_text=True)
    
    # Or disable extraction if you just want to collect:
    # main_normalized(extract_text=False)
    
    # Or use raw mode (no normalization):
    # main_raw()