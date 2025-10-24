import requests
from datetime import datetime
from typing import List, Optional
import logging

from sources.base import NewsSource
from models.article import Article, BiasRating
from config.settings import MEDIASTACK_BASE_URL, CATEGORIES, TRUSTED_SOURCES, BIAS_BALANCE_SOURCES

logger = logging.getLogger(__name__)

class MediaStackSource(NewsSource):
    """MediaStack API source implementation."""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = MEDIASTACK_BASE_URL
        
    def fetch_articles(self, category: str, country: str = 'us', 
                      max_articles: int = 5) -> List[Article]:
        """Fetch articles from MediaStack."""
        try:
            # Get the MediaStack category name
            mediastack_category = CATEGORIES.get(category, {}).get("mediastack", "general")
            
            params = {
                'access_key': self.api_key,
                'categories': mediastack_category,
                'countries': country,
                'limit': max_articles,
                'languages': 'en',
                'sort': 'published_desc'
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if "error" in data:
                logger.error(f"MediaStack error: {data['error'].get('message', 'Unknown error')}")
                return []
            
            articles = []
            for item in data.get("data", [])[:max_articles]:
                article = self._parse_article(item, category)
                if article:
                    articles.append(article)
                    
            return self.deduplicate_articles(articles)
            
        except requests.RequestException as e:
            logger.error(f"Error fetching from MediaStack: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in MediaStack fetch: {e}")
            return []
    
    def search_articles(self, query: str, max_articles: int = 5) -> List[Article]:
        """Search for articles by keyword."""
        try:
            params = {
                'access_key': self.api_key,
                'keywords': query,
                'limit': max_articles,
                'languages': 'en',
                'sort': 'published_desc'
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if "error" in data:
                logger.error(f"MediaStack search error: {data['error'].get('message', 'Unknown error')}")
                return []
            
            articles = []
            for item in data.get("data", [])[:max_articles]:
                article = self._parse_article(item)
                if article:
                    articles.append(article)
                    
            return self.deduplicate_articles(articles)
            
        except requests.RequestException as e:
            logger.error(f"Error searching MediaStack: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in MediaStack search: {e}")
            return []
    
    def _parse_article(self, item: dict, category: Optional[str] = None) -> Optional[Article]:
        """Parse raw article data into Article object."""
        try:
            # Parse date
            published_at = None
            if item.get("published_at"):
                try:
                    published_at = datetime.fromisoformat(item["published_at"].replace("Z", "+00:00"))
                except:
                    published_at = datetime.now()
            
            # Get source name
            source = item.get("source", "Unknown Source")
            
            # Determine bias rating
            bias_rating = self._determine_bias(source)
            
            # Calculate credibility score
            credibility_score = self._calculate_credibility(source, item)
            
            # Check if source is known to have paywall
            from config.settings import PAYWALL_SOURCES
            has_paywall = any(paywall_source.lower() in source.lower() 
                            for paywall_source in PAYWALL_SOURCES)
            
            return Article(
                title=item.get("title", "No Title"),
                source=source,
                url=item.get("url", ""),
                published_at=published_at or datetime.now(),
                description=item.get("description"),
                content=None,  # MediaStack doesn't provide full content
                category=category or item.get("category"),
                has_paywall=has_paywall,
                bias_rating=bias_rating,
                credibility_score=credibility_score,
                api_source="mediastack"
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
        
        # Has description
        if article_data.get("description") and len(article_data["description"]) > 50:
            score += 0.1
        
        return min(score, 1.0)