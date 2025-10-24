import logging
from datetime import datetime
from typing import Dict, List, Optional
import json
import sys
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import our modules
from config.settings import (
    NEWSAPI_KEY, MEDIASTACK_KEY, HF_TOKEN,
    CATEGORIES, MAX_ARTICLES_PER_CATEGORY, DEFAULT_COUNTRY
)
from sources.newsapi_source import NewsAPISource
from sources.mediastack_source import MediaStackSource
from processors.summarizer import Summarizer
from processors.paywall_detector import PaywallDetector
from processors.bias_checker import BiasChecker
from models.article import Article, NewsCollection
from utils.helpers import (
    format_article_summary, merge_articles_from_sources,
    save_articles_to_json, load_articles_from_json,
    create_daily_digest
)

class NewsAgent:
    """Main news aggregation and summarization agent."""
    
    def __init__(self):
        """Initialize the news agent with all components."""
        self.sources = {}
        
        if NEWSAPI_KEY:
            self.sources['newsapi'] = NewsAPISource(NEWSAPI_KEY)
            logger.info("NewsAPI source initialized")
        else:
            logger.warning("NewsAPI key not found")
            
        if MEDIASTACK_KEY:
            self.sources['mediastack'] = MediaStackSource(MEDIASTACK_KEY)
            logger.info("MediaStack source initialized")
        else:
            logger.warning("MediaStack key not found")
            
        # Initialize processors
        self.summarizer = Summarizer(HF_TOKEN) if HF_TOKEN else None
        self.paywall_detector = PaywallDetector()
        self.bias_checker = BiasChecker()
        
        if not self.summarizer:
            logger.warning("HuggingFace token not found - summarization disabled")
            
    def fetch_news(self, categories: Optional[List[str]] = None, 
                  use_cache: bool = True) -> Dict[str, List[Article]]:
        """Fetch news from all sources for specified categories.
        
        Args:
            categories: List of categories to fetch (None for all)
            use_cache: Whether to use cached articles if available
            
        Returns:
            Dictionary of articles by category
        """
        # Check cache first
        if use_cache:
            cached = load_articles_from_json()
            if cached:
                logger.info("Using cached articles")
                return cached
                
        categories = categories or list(CATEGORIES.keys())
        all_articles = {}
        
        for category in categories:
            logger.info(f"Fetching news for category: {category}")
            category_articles = []
            
            # Fetch from each source
            for source_name, source in self.sources.items():
                try:
                    articles = source.fetch_articles(
                        category, 
                        DEFAULT_COUNTRY, 
                        MAX_ARTICLES_PER_CATEGORY
                    )
                    logger.info(f"  {source_name}: {len(articles)} articles")
                    category_articles.extend(articles)
                except Exception as e:
                    logger.error(f"Error fetching from {source_name}: {e}")
                    
            # Merge and deduplicate
            merged = merge_articles_from_sources({"combined": category_articles})
            
            # Process each article
            for article in merged:
                # Check for paywall
                has_paywall, paywall_type = self.paywall_detector.detect_paywall(
                    article.url, article.source
                )
                article.has_paywall = has_paywall
                
                # Summarize if content available
                if self.summarizer and article.content:
                    article.summary = self.summarizer.summarize(article.content)
                elif self.summarizer and article.description:
                    article.summary = self.summarizer.summarize(article.description)
                    
            all_articles[category] = merged
            
        # Save to cache
        save_articles_to_json(all_articles)
        
        return all_articles
        
    def create_balanced_feed(self, articles: Dict[str, List[Article]], 
                           max_per_category: int = 5) -> NewsCollection:
        """Create a balanced news feed from fetched articles.
        
        Args:
            articles: Dictionary of articles by category
            max_per_category: Maximum articles per category
            
        Returns:
            Balanced NewsCollection
        """
        collection = NewsCollection(
            articles={},
            generated_at=datetime.now()
        )
        
        for category, article_list in articles.items():
            # Get balanced selection
            balanced = collection.get_balanced_selection(category, max_per_category)
            
            # If not enough balanced articles, use what we have
            if len(balanced) < max_per_category:
                balanced = article_list[:max_per_category]
                
            collection.articles[category] = balanced
            
        return collection
        
    def generate_report(self, collection: NewsCollection, 
                       output_format: str = "text") -> str:
        """Generate a news report from the collection.
        
        Args:
            collection: NewsCollection to report on
            output_format: Format for output (text, json, html)
            
        Returns:
            Formatted report
        """
        if output_format == "json":
            data = {
                "generated_at": collection.generated_at.isoformat(),
                "categories": {}
            }
            
            for category, articles in collection.articles.items():
                data["categories"][category] = [a.to_dict() for a in articles]
                
            return json.dumps(data, indent=2)
            
        elif output_format == "html":
            return self._generate_html_report(collection)
            
        else:  # text format
            lines = [
                "=" * 60,
                "AI NEWS AGENT - BALANCED NEWS DIGEST",
                "=" * 60,
                f"Generated: {collection.generated_at.strftime('%B %d, %Y at %I:%M %p')}",
                "",
                "This digest provides balanced coverage from multiple perspectives",
                "Sources marked with ⚠️ may require subscription",
                "",
                "=" * 60,
                ""
            ]
            
            # Add balance report
            balance_report = self.bias_checker.create_balance_report(collection.articles)
            lines.append(balance_report)
            lines.append("")
            lines.append("=" * 60)
            lines.append("")
            
            # Add articles by category
            for category, articles in collection.articles.items():
                if not articles:
                    continue
                    
                lines.append(f"📂 {category.upper()}")
                lines.append("-" * 50)
                
                for i, article in enumerate(articles, 1):
                    lines.append(f"\n{i}. {format_article_summary(article)}")
                    
                lines.append("")
                
            lines.append("=" * 60)
            lines.append("🤖 End of digest - Stay informed, stay balanced!")
            
            return "\n".join(lines)
            


def main():
    """Main entry point for the application."""
    print("Starting AI News Agent...")
    print("=" * 60)
    
    # Initialize agent
    agent = NewsAgent()
    
    if not agent.sources:
        print("No news sources configured. Please check your API keys.")
        sys.exit(1)
        
    # Fetch news
    print("Fetching news from multiple sources...")
    articles = agent.fetch_news(use_cache=False)  # Force fresh fetch
    
    # Create balanced feed
    print("Creating balanced news feed...")
    collection = agent.create_balanced_feed(articles)
    
    # Generate reports
    print("Generating reports...")
    
    # Text report
    text_report = agent.generate_report(collection, "text")
    with open("news_digest.txt", "w", encoding="utf-8") as f:
        f.write(text_report)
    print("Text report saved to news_digest.txt")
        
    # JSON report
    json_report = agent.generate_report(collection, "json")
    with open("news_digest.json", "w", encoding="utf-8") as f:
        f.write(json_report)
    print("JSON report saved to news_digest.json")
    
    # Print summary to console
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    total_articles = sum(len(articles) for articles in collection.articles.values())
    print(f"Total articles processed: {total_articles}")
    print(f"Categories covered: {', '.join(collection.articles.keys())}")
    
    # Print balance metrics
    for category, articles in collection.articles.items():
        if articles:
            metrics = agent.bias_checker.check_collection_balance(articles)
            print(f"\n{category.upper()}:")
            print(f"  Balance score: {metrics['balance_score']:.1%}")
            print(f"  Sources: {metrics['unique_sources']}")
    
    print("\n" + "=" * 60)
    print("News agent completed successfully!")
    print("Remember: A balanced news diet includes multiple perspectives!")

if __name__ == "__main__":
    main()