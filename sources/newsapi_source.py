import requests
from datetime import datetime
from typing import List, Optional
import logging

from sources.base import NewsSource
from models.article import Article, BiasRating
from config.settings import NEWSAPI_BASE_URL, CATEGORIES, TRUSTED_SOURCES, BIAS_BALANCE_SOURCES

logger = logging.getLogger(__name__)

class NewsAPISource(NewsSource):
    """NewsAPI.org source implementation."""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = NEWSAPI_BASE_URL
        
    def fetch_articles(self, category: str, country: str = 'us', 
                      max_articles: int = 5) -> List[Article]:
        """Fetch articles from NewsAPI."""
        try:
            # Get the NewsAPI category name
            newsapi_category = CATEGORIES.get(category, {}).get("newsapi", "general")
            
            url = f"{self.base_url}?country={country}&category={newsapi_category}&pageSize={max_articles}&apiKey={self.api_key}"
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("status") != "ok":
                logger.error(f"NewsAPI error: {data.get('message', 'Unknown error')}")
                return []
            
            articles = []
            for item in data.get("articles", [])[:max_articles]:
                article = self._parse_article(item, category)
                if article:
                    articles.append(article)
                    
            return self.deduplicate_articles(articles)
            
        except requests.RequestException as e:
            logger.error(f"Error fetching from NewsAPI: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in NewsAPI fetch: {e}")
            return []
    
    def search_articles(self, query: str, max_articles: int = 5) -> List[Article]:
        """Search for articles by keyword."""
        try:
            url = f"https://newsapi.org/v2/everything?q={query}&sortBy=relevancy&pageSize={max_articles}&apiKey={self.api_key}"
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("status") != "ok":
                logger.error(f"NewsAPI search error: {data.get('message', 'Unknown error')}")
                return []
            
            articles = []
            for item in data.get("articles", [])[:max_articles]:
                article = self._parse_article(item)
                if article:
                    articles.append(article)
                    
            return self.deduplicate_articles(articles)
            
        except requests.RequestException as e:
            logger.error(f"Error searching NewsAPI: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in NewsAPI search: {e}")
            return []
    
    def _parse_article(self, item: dict, category: Optional[str] = None) -> Optional[Article]:
        """Parse raw article data into Article object."""
        try:
            # Parse date
            published_at = None
            if item.get("publishedAt"):
                try:
                    published_at = datetime.fromisoformat(item["publishedAt"].replace("Z", "+00:00"))
                except:
                    published_at = datetime.now()
            
            # Get source name
            source = item.get("source", {}).get("name", "Unknown Source")
            
            # Determine bias rating
            bias_rating = self._determine_bias(source)
            
            # Calculate credibility score
            credibility_score = self._calculate_credibility(source, item)
            
            return Article(
                title=item.get("title", "No Title"),
                source=source,
                url=item.get("url", ""),
                published_at=published_at or datetime.now(),
                description=item.get("description"),
                content=item.get("content"),
                category=category,
                bias_rating=bias_rating,
                credibility_score=credibility_score,
                api_source="newsapi"
            )
        except Exception as e:
            logger.error(f"Error parsing article: {e}")
            return None
    
    def _determine_bias(self, source: str) -> BiasRating:
        """Determine political bias of a news source."""
        source_lower = source.lower()
        
        for bias, sources in BIAS_BALANCE_SOURCES.items():
            if any(s.lower() in source_lower for s in sources):
                if bias == "left":
                    return BiasRating.LEFT
                elif bias == "right":
                    return BiasRating.RIGHT
                elif bias == "center":
                    return BiasRating.CENTER
                    
        return BiasRating.UNKNOWN
    
    def _calculate_credibility(self, source: str, article_data: dict) -> float:
        """Calculate credibility score based on various factors."""
        score = 0.5  # Base score
        
        # Trusted source bonus
        if any(trusted.lower() in source.lower() for trusted in TRUSTED_SOURCES):
            score += 0.3
        
        # Has author
        if article_data.get("author"):
            score += 0.1
        
        # Has content
        if article_data.get("content") and len(article_data["content"]) > 100:
            score += 0.1
        
        return min(score, 1.0)