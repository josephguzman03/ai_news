"""
Phase 1: Collect articles from APIs and extract text.

Output: data/YYYYMMDD_collected.json
"""

import json
import os
from datetime import datetime

from collector_srcs import news, media, guardian, reddit
from normalization.collector_normalized import ConcurrentAPIFetcher
from article_extraction.article_extractor import ArticleExtractor


def create_tasks(fetcher):
    """Create API fetch tasks for all interests."""
    tasks = []
    
    # Technology
    tasks.append(fetcher.add_task("NewsAPI_Technology", news.fetch_by_category, "technology", 5))
    tasks.append(fetcher.add_task("Guardian_Technology", guardian.fetch_guardian_articles, section="technology", page_size=5))
    tasks.append(fetcher.add_task("Mediastack_Technology", media.fetch_articles, limit=5, categories="technology"))
    tasks.append(fetcher.add_task("Reddit_Technology", reddit.fetch_reddit_news, subreddit="technology", limit=5, sort="hot"))
    
    # Health
    tasks.append(fetcher.add_task("NewsAPI_Health", news.fetch_by_category, "health", 5))
    tasks.append(fetcher.add_task("Guardian_Health", guardian.fetch_guardian_articles, query="health", page_size=5))
    tasks.append(fetcher.add_task("Mediastack_Health", media.fetch_articles, limit=5, categories="health"))
    tasks.append(fetcher.add_task("Reddit_Health", reddit.fetch_reddit_news, subreddit="health", limit=5, sort="hot"))
    
    # Sports
    tasks.append(fetcher.add_task("NewsAPI_Sports", news.fetch_by_category, "sports", 5))
    tasks.append(fetcher.add_task("Guardian_Sports", guardian.fetch_guardian_articles, section="sport", page_size=5))
    tasks.append(fetcher.add_task("Mediastack_Sports", media.fetch_articles, limit=5, categories="sports"))
    tasks.append(fetcher.add_task("Reddit_Sports", reddit.fetch_reddit_news, subreddit="sports", limit=5, sort="hot"))
    
    # Business
    tasks.append(fetcher.add_task("NewsAPI_Business", news.fetch_by_category, "business", 5))
    tasks.append(fetcher.add_task("Guardian_Business", guardian.fetch_guardian_articles, section="business", page_size=5))
    tasks.append(fetcher.add_task("Mediastack_Business", media.fetch_articles, limit=5, categories="business"))
    tasks.append(fetcher.add_task("Reddit_Business", reddit.fetch_reddit_news, subreddit="business", limit=5, sort="hot"))
    
    # Internal Affairs (US News)
    tasks.append(fetcher.add_task("NewsAPI_InternalAffairs", news.fetch_breaking_news, country="us", limit=5))
    tasks.append(fetcher.add_task("Guardian_InternalAffairs", guardian.fetch_guardian_articles, section="us-news", page_size=5))
    tasks.append(fetcher.add_task("Mediastack_InternalAffairs", media.fetch_articles, limit=5, countries="us"))
    tasks.append(fetcher.add_task("Reddit_InternalAffairs", reddit.fetch_reddit_news, subreddit="news", limit=5, sort="hot"))
    
    # World News
    tasks.append(fetcher.add_task("NewsAPI_WorldNews", news.fetch_all_articles, "", pages=1))
    tasks.append(fetcher.add_task("Guardian_WorldNews", guardian.fetch_guardian_articles, section="world", page_size=5))
    tasks.append(fetcher.add_task("Reddit_WorldNews", reddit.fetch_reddit_news, subreddit="worldnews", limit=5, sort="hot"))
    
    # Breaking News
    tasks.append(fetcher.add_task("NewsAPI_Breaking", news.fetch_breaking_news, limit=10))
    tasks.append(fetcher.add_task("Guardian_Breaking", guardian.fetch_guardian_articles, order_by="newest", page_size=10))
    tasks.append(fetcher.add_task("Reddit_Breaking", reddit.fetch_reddit_news, subreddit="all", limit=10, sort="hot"))
    
    return tasks


def extract_text(articles):
    """Extract full text from articles that need it."""
    print("\n" + "="*60)
    print("EXTRACTING ARTICLE TEXT")
    print("="*60 + "\n")
    
    needs_extraction = []
    for i, article in enumerate(articles):
        if not article.get('full_text') or article.get('extraction_status') != 'success':
            needs_extraction.append(i)
    
    print(f"Total: {len(articles)}")
    print(f"Need extraction: {len(needs_extraction)}")
    
    if not needs_extraction:
        print("\n All articles already have text!")
        return articles
    
    extractor = ArticleExtractor(rate_limit=2.0)
    
    for idx in needs_extraction:
        article = articles[idx]
        print(f"\n[{idx+1}/{len(articles)}]", end='')
        
        result = extractor.extract_article(article)
        
        article['full_text'] = result['full_text']
        article['word_count'] = result['word_count']
        article['extraction_method'] = result['extraction_method']
        article['extraction_status'] = result['extraction_status']
        article['extraction_timestamp'] = result['extraction_timestamp']
        
        if result.get('error_message'):
            article['extraction_error'] = result['error_message']
    
    extractor.print_stats()
    
    return articles


def main():
    print("\n" + "="*60)
    print("PHASE 1: COLLECTING ARTICLES")
    print("="*60 + "\n")
    
    # Fetch from APIs
    fetcher = ConcurrentAPIFetcher(
        max_workers=4,
        base_dir='data',
        normalize=True
    )
    
    tasks = create_tasks(fetcher)
    fetcher.fetch_all(tasks, save_json=False)
    
    articles = fetcher.get_all_articles_combined()
    
    # Count by source
    sources = {}
    for article in articles:
        source = article.get('source_api', 'Unknown')
        sources[source] = sources.get(source, 0) + 1
    
    print(f"\n Collected {len(articles)} articles")
    for source, count in sources.items():
        print(f"   {source}: {count}")
    
    # Extract text
    articles = extract_text(articles)
    
    # Save output
    today = datetime.now().strftime('%Y%m%d')
    output_path = f"data/{today}_collected.json"
    
    os.makedirs("data", exist_ok=True)
    
    output = {
        'metadata': {
            'phase': 'collected',
            'timestamp': datetime.now().isoformat(),
            'total_articles': len(articles),
            'articles_with_text': sum(1 for a in articles if a.get('full_text'))
        },
        'articles': articles
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print("\n" + "="*60)
    print("PHASE 1 COMPLETE")
    print("="*60)
    print(f"\n  Articles: {len(articles)}")
    print(f"  With text: {output['metadata']['articles_with_text']}")
    print(f" Saved: {output_path}")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()