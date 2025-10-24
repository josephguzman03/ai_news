from abc import ABC, abstractmethod
from typing import List, Optional
from models.article import Article
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsSource(ABC):
    """Abstract base class for news sources."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.source_name = self.__class__.__name__
        
    @abstractmethod
    def fetch_articles(self, category: str, country: str = 'us', 
                      max_articles: int = 5) -> List[Article]:
        """Fetch articles from the news source.
        
        Args:
            category: News category to fetch
            country: Country code for news
            max_articles: Maximum number of articles to fetch
            
        Returns:
            List of Article objects
        """
        pass
    
    @abstractmethod
    def search_articles(self, query: str, max_articles: int = 5) -> List[Article]:
        """Search for articles by keyword.
        
        Args:
            query: Search query
            max_articles: Maximum number of articles to return
            
        Returns:
            List of Article objects
        """
        pass
    
    def deduplicate_articles(self, articles: List[Article]) -> List[Article]:
        """Remove duplicate articles based on title and source.
        
        Args:
            articles: List of articles to deduplicate
            
        Returns:
            Deduplicated list of articles
        """
        seen = set()
        unique_articles = []
        
        for article in articles:
            article_key = (article.title.lower().strip(), article.source.lower())
            if article_key not in seen:
                seen.add(article_key)
                unique_articles.append(article)
            else:
                logger.debug(f"Duplicate article removed: {article.title} from {article.source}")
                
        return unique_articles
    
    def filter_by_credibility(self, articles: List[Article], 
                            min_credibility: float = 0.5) -> List[Article]:
        """Filter articles by credibility score.
        
        Args:
            articles: List of articles to filter
            min_credibility: Minimum credibility score (0-1)
            
        Returns:
            Filtered list of articles
        """
        return [a for a in articles if a.credibility_score >= min_credibility]