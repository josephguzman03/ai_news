from typing import List, Dict, Optional
from datetime import datetime, timedelta
import hashlib
import json
import logging

from models.article import Article

logger = logging.getLogger(__name__)

def format_article_summary(article: Article, include_paywall: bool = True) -> str:
    """Format an article for display.
    
    Args:
        article: Article to format
        include_paywall: Whether to include paywall warning
        
    Returns:
        Formatted string
    """
    lines = []
    
    # Title and source
    lines.append(f"**{article.title}**")
    lines.append(f"   Source: {article.source} | {format_time_ago(article.published_at)}")
    
    # Paywall warning
    if include_paywall and article.has_paywall:
        lines.append(f"   ⚠️ May require subscription")
        
    # Bias indicator
    bias_emoji = {
        "left": "Left",
        "center": "Centered",
        "right": "Right",
        "unknown": "Unknown"
    }
    
    bias_key = "unknown"
    if "left" in article.bias_rating.value:
        bias_key = "left"
    elif "right" in article.bias_rating.value:
        bias_key = "right"
    elif "center" in article.bias_rating.value:
        bias_key = "center"
        
    lines.append(f"   Perspective: {bias_emoji.get(bias_key, '❓')}")
    
    # Summary or description
    if article.summary:
        lines.append(f"    {article.summary}")
    elif article.description:
        lines.append(f"    {article.description[:300]}...")
        
    # URL
    lines.append(f"    {article.url}")
    
    return "\n".join(lines)

def format_time_ago(dt: datetime) -> str:
    """Format datetime as time ago string.
    
    Args:
        dt: Datetime to format
        
    Returns:
        Formatted string like "2 hours ago"
    """
    if not dt:
        return "Unknown time"
        
    now = datetime.now(dt.tzinfo)
    delta = now - dt
    
    if delta.days > 7:
        return dt.strftime("%B %d, %Y")
    elif delta.days > 0:
        return f"{delta.days} day{'s' if delta.days > 1 else ''} ago"
    elif delta.seconds > 3600:
        hours = delta.seconds // 3600
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    elif delta.seconds > 60:
        minutes = delta.seconds // 60
        return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
    else:
        return "Just now"

def merge_articles_from_sources(source_articles: Dict[str, List[Article]]) -> List[Article]:
    """Merge articles from multiple sources, removing duplicates.
    
    Args:
        source_articles: Dictionary mapping source names to article lists
        
    Returns:
        Merged and deduplicated list of articles
    """
    all_articles = []
    seen_titles = set()
    seen_urls = set()
    
    for source_name, articles in source_articles.items():
        for article in articles:
            # Create normalized title for comparison
            normalized_title = article.title.lower().strip()
            title_hash = hashlib.md5(normalized_title.encode()).hexdigest()
            
            # Check for duplicates
            if title_hash not in seen_titles and article.url not in seen_urls:
                all_articles.append(article)
                seen_titles.add(title_hash)
                seen_urls.add(article.url)
            else:
                logger.debug(f"Duplicate article removed: {article.title}")
                
    # Sort by published date (newest first)
    all_articles.sort(key=lambda x: x.published_at, reverse=True)
    
    return all_articles

def save_articles_to_json(articles: Dict[str, List[Article]], filename: str = "news_cache.json"):
    """Save articles to JSON file for caching.
    
    Args:
        articles: Dictionary of articles by category
        filename: Output filename
    """
    try:
        data = {}
        for category, article_list in articles.items():
            data[category] = [article.to_dict() for article in article_list]
            
        data["generated_at"] = datetime.now().isoformat()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            
        logger.info(f"Saved {sum(len(v) for v in articles.values())} articles to {filename}")
        
    except Exception as e:
        logger.error(f"Error saving articles to JSON: {e}")

def load_articles_from_json(filename: str = "news_cache.json", 
                           max_age_hours: int = 6) -> Optional[Dict[str, List[Article]]]:
    """Load articles from JSON cache if recent enough.
    
    Args:
        filename: Input filename
        max_age_hours: Maximum age of cache in hours
        
    Returns:
        Dictionary of articles by category or None if cache is stale/missing
    """
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        # Check cache age
        generated_at = datetime.fromisoformat(data.get("generated_at", ""))
        if datetime.now() - generated_at > timedelta(hours=max_age_hours):
            logger.info("Cache is too old, ignoring")
            return None
            
        # Reconstruct articles
        articles = {}
        for category, article_list in data.items():
            if category == "generated_at":
                continue
                
            articles[category] = []
            for article_data in article_list:
                # Convert back to Article object
                article = Article(
                    title=article_data["title"],
                    source=article_data["source"],
                    url=article_data["url"],
                    published_at=datetime.fromisoformat(article_data["published_at"]),
                    description=article_data.get("description"),
                    content=article_data.get("content"),
                    summary=article_data.get("summary"),
                    category=article_data.get("category"),
                    has_paywall=article_data.get("has_paywall", False),
                    credibility_score=article_data.get("credibility_score", 0.5),
                    api_source=article_data.get("api_source", "unknown")
                )
                articles[category].append(article)
                
        logger.info(f"Loaded {sum(len(v) for v in articles.values())} articles from cache")
        return articles
        
    except FileNotFoundError:
        logger.info("No cache file found")
        return None
    except Exception as e:
        logger.error(f"Error loading cache: {e}")
        return None

def create_daily_digest(articles_by_category: Dict[str, List[Article]], 
                       max_per_category: int = 3) -> str:
    """Create a daily digest summary.
    
    Args:
        articles_by_category: Articles organized by category
        max_per_category: Maximum articles per category
        
    Returns:
        Formatted digest string
    """
    lines = [
        "Daily News Digest",
        f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
        "=" * 50,
        ""
    ]
    
    total_articles = 0
    
    for category, articles in articles_by_category.items():
        if not articles:
            continue
            
        lines.append(f"## {category.upper()}")
        lines.append("-" * 30)
        
        for article in articles[:max_per_category]:
            total_articles += 1
            lines.append(format_article_summary(article))
            lines.append("")
            
    lines.append("=" * 50)
    lines.append(f"Total articles: {total_articles}")
    
    return "\n".join(lines)