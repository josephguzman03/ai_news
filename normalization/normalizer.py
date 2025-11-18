"""
Data normalization module for news aggregation system.
Transforms data from different APIs into a consistent schema.
"""

from datetime import datetime


class ArticleNormalizer:
    """
    Normalizes articles from different news sources into a consistent schema.
    
    Normalized Schema:
    {
        "id": str,              # Unique identifier (generated)
        "source_api": str,      # Which API this came from
        "interest": str,        # Interest category (Technology, Health, etc.)
        "title": str,           # Article title
        "url": str,             # Article URL
        "published_at": str,    # ISO format datetime
        "author": str,          # Author name(s)
        "description": str,     # Article summary/description
        "source_name": str,     # Publication/source name
        "category": str,        # Section/category
        "metadata": dict        # Source-specific extra fields
    }
    """
    
    @staticmethod
    def normalize_newsapi_article(article):
        """Normalize a NewsAPI article."""
        return {
            "id": ArticleNormalizer._generate_id("newsapi", article.get("url", "")),
            "source_api": "NewsAPI",
            "title": article.get("title", ""),
            "url": article.get("url", ""),
            "published_at": article.get("publishedAt", ""),
            "author": article.get("author", "Unknown"),
            "description": article.get("description", ""),
            "source_name": article.get("source", {}).get("name", "Unknown"),
            "category": article.get("source", {}).get("id", "general"),
            "metadata": {
                "content": article.get("content", ""),
                "url_to_image": article.get("urlToImage", "")
            }
        }
    
    @staticmethod
    def normalize_mediastack_article(article):
        """Normalize a Mediastack article."""
        return {
            "id": ArticleNormalizer._generate_id("mediastack", article.get("url", "")),
            "source_api": "Mediastack",
            "title": article.get("title", ""),
            "url": article.get("url", ""),
            "published_at": article.get("published_at", ""),
            "author": article.get("author", "Unknown"),
            "description": article.get("description", ""),
            "source_name": article.get("source", "Unknown"),
            "category": article.get("category", "general"),
            "metadata": {
                "country": article.get("country", ""),
                "language": article.get("language", ""),
                "image": article.get("image", "")
            }
        }
    
    @staticmethod
    def normalize_guardian_article(article):
        """Normalize a Guardian article."""
        fields = article.get("fields", {})
        
        return {
            "id": ArticleNormalizer._generate_id("guardian", article.get("webUrl", "")),
            "source_api": "Guardian",
            "title": fields.get("headline", article.get("webTitle", "")),
            "url": article.get("webUrl", ""),
            "published_at": article.get("webPublicationDate", ""),
            "author": fields.get("byline", "Unknown"),
            "description": fields.get("trailText", ""),
            "source_name": "The Guardian",
            "category": article.get("sectionName", "general"),
            "metadata": {
                "section_id": article.get("sectionId", ""),
                "type": article.get("type", ""),
                "api_url": article.get("apiUrl", "")
            }
        }
    
    @staticmethod
    def normalize_reddit_article(article):
        """Normalize a Reddit post."""
        return {
            "id": ArticleNormalizer._generate_id("reddit", article.get("url", "")),
            "source_api": "Reddit",
            "title": article.get("title", ""),
            "url": article.get("url", ""),
            "published_at": datetime.now().isoformat(),  # Reddit API doesn't return timestamp in this format
            "author": "Reddit User",
            "description": f"Reddit post with {article.get('score', 0)} upvotes and {article.get('comments', 0)} comments",
            "source_name": f"r/{article.get('subreddit', 'unknown')}",
            "category": article.get("subreddit", "general"),
            "metadata": {
                "score": article.get("score", 0),
                "num_comments": article.get("comments", 0),
                "subreddit": article.get("subreddit", "")
            }
        }
    
    @staticmethod
    def _generate_id(source, url):
        """Generate a unique ID for an article."""
        import hashlib
        unique_string = f"{source}_{url}_{datetime.now().isoformat()}"
        return hashlib.md5(unique_string.encode()).hexdigest()
    
    @classmethod
    def normalize_batch(cls, source_name, articles):
        """
        Normalize a batch of articles from a specific source.
        
        Args:
            source_name: Name of the source API (e.g., "NewsAPI_Technology", "Guardian_Health")
            articles: List of raw articles from the API
            
        Returns:
            List of normalized articles
        """
        # Parse source_name to extract source_api and interest
        # Format: "NewsAPI_Technology" or "Reddit_Hot" or "Guardian_Breaking"
        if '_' in source_name:
            parts = source_name.split('_', 1)  # Split only on first underscore
            source_api = parts[0]
            interest = parts[1] if len(parts) > 1 else None
        else:
            source_api = source_name
            interest = None
        
        # Map source_api to normalizer functions
        normalizers = {
            "NewsAPI": cls.normalize_newsapi_article,
            "Mediastack": cls.normalize_mediastack_article,
            "Guardian": cls.normalize_guardian_article,
            "Reddit": cls.normalize_reddit_article,
        }
        
        normalizer = normalizers.get(source_api)
        if not normalizer:
            print(f"Warning: No normalizer found for source '{source_api}'")
            return articles
        
        normalized = []
        for article in articles:
            try:
                normalized_article = normalizer(article)
                # Update source_api to just the source (not "NewsAPI_Technology")
                normalized_article['source_api'] = source_api
                # Add interest field
                normalized_article['interest'] = interest
                normalized.append(normalized_article)
            except Exception as e:
                print(f"Error normalizing article from {source_name}: {str(e)}")
                continue
        
        return normalized


def normalize_all_sources(results):
    """
    Normalize all articles from all sources.
    
    Args:
        results: Dictionary with source names as keys and result dicts as values
                 (from ConcurrentAPIFetcher)
    
    Returns:
        Dictionary with source names as keys and normalized article lists as values
    """
    normalized_results = {}
    
    for source_name, result in results.items():
        if result['status'] == 'success' and result['data']:
            normalized_articles = ArticleNormalizer.normalize_batch(
                source_name, 
                result['data']
            )
            normalized_results[source_name] = normalized_articles
            print(f"✓ Normalized {len(normalized_articles)} articles from {source_name}")
        else:
            normalized_results[source_name] = []
    
    return normalized_results


def get_all_articles_flat(normalized_results):
    """
    Flatten all normalized articles into a single list.
    
    Args:
        normalized_results: Dictionary of normalized articles by source
        
    Returns:
        Single flat list of all articles
    """
    all_articles = []
    for source_name, articles in normalized_results.items():
        all_articles.extend(articles)
    
    return all_articles


def get_articles_by_timeframe(articles, start_date=None, end_date=None):
    """
    Filter articles by timeframe.
    
    Args:
        articles: List of normalized articles
        start_date: ISO format date string
        end_date: ISO format date string
        
    Returns:
        Filtered list of articles
    """
    filtered = articles
    
    if start_date:
        filtered = [a for a in filtered if a['published_at'] >= start_date]
    if end_date:
        filtered = [a for a in filtered if a['published_at'] <= end_date]
    
    return filtered


# # Example usage and testing
# if __name__ == "__main__":
#     # Test with sample data
#     sample_newsapi = {
#         "title": "Test Article",
#         "url": "https://example.com",
#         "publishedAt": "2025-11-13T12:00:00Z",
#         "author": "John Doe",
#         "description": "Test description",
#         "source": {"name": "Example News", "id": "example"},
#         "content": "Full content here",
#         "urlToImage": "https://example.com/image.jpg"
#     }
    
#     normalized = ArticleNormalizer.normalize_newsapi_article(sample_newsapi)
#     print("Normalized NewsAPI article:")
#     print(normalized)