from typing import List, Dict, Tuple
from collections import Counter
import logging

from models.article import Article, BiasRating
from config.settings import BIAS_BALANCE_SOURCES

logger = logging.getLogger(__name__)

class BiasChecker:
    """Checks and balances bias in news coverage."""
    
    BIAS_KEYWORDS = {
        "left": [
            "progressive", "liberal", "social justice", "equality", "inclusive",
            "climate crisis", "systemic", "marginalized", "diversity"
        ],
        "right": [
            "conservative", "traditional", "freedom", "liberty", "patriot",
            "law and order", "family values", "free market", "constitutional"
        ]
    }
    
    # Emotional/loaded language indicators
    LOADED_LANGUAGE = {
        "extreme_positive": ["hero", "champion", "brilliant", "tremendous", "fantastic"],
        "extreme_negative": ["disaster", "horrible", "terrible", "catastrophe", "crisis"],
        "fear": ["threat", "danger", "risk", "warning", "alarming"],
        "anger": ["outrage", "furious", "scandal", "shocking", "unacceptable"]
    }
    
    def __init__(self):
        self.balance_sources = BIAS_BALANCE_SOURCES
        
    def check_collection_balance(self, articles: List[Article]) -> Dict[str, float]:
        """Check the overall balance of a collection of articles.
        
        Args:
            articles: List of articles to check
            
        Returns:
            Dictionary with balance metrics
        """
        if not articles:
            return {"balance_score": 0.5, "diversity_score": 0.0}
            
        # Count bias ratings
        bias_counts = Counter(article.bias_rating for article in articles)
        total = len(articles)
        
        # Calculate balance score (0 = all one side, 1 = perfectly balanced)
        left_count = bias_counts.get(BiasRating.LEFT, 0) + bias_counts.get(BiasRating.FAR_LEFT, 0)
        right_count = bias_counts.get(BiasRating.RIGHT, 0) + bias_counts.get(BiasRating.FAR_RIGHT, 0)
        center_count = bias_counts.get(BiasRating.CENTER, 0) + bias_counts.get(BiasRating.CENTER_LEFT, 0) + bias_counts.get(BiasRating.CENTER_RIGHT, 0)
        
        # Calculate balance score
        if total == 0:
            balance_score = 0.5
        else:
            # Ideal is 1/3 each for left, center, right
            left_ratio = left_count / total
            right_ratio = right_count / total
            center_ratio = center_count / total
            
            # Calculate deviation from ideal
            ideal_ratio = 1/3
            deviation = abs(left_ratio - ideal_ratio) + abs(right_ratio - ideal_ratio) + abs(center_ratio - ideal_ratio)
            balance_score = max(0, 1 - (deviation / 2))  # Normalize to 0-1
            
        # Calculate source diversity
        unique_sources = len(set(article.source for article in articles))
        diversity_score = min(unique_sources / max(5, len(articles)), 1.0)
        
        return {
            "balance_score": balance_score,
            "diversity_score": diversity_score,
            "left_percentage": (left_count / total * 100) if total > 0 else 0,
            "center_percentage": (center_count / total * 100) if total > 0 else 0,
            "right_percentage": (right_count / total * 100) if total > 0 else 0,
            "total_articles": total,
            "unique_sources": unique_sources
        }
        
    def detect_loaded_language(self, text: str) -> Dict[str, List[str]]:
        """Detect loaded or emotional language in text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary of detected loaded language by category
        """
        if not text:
            return {}
            
        text_lower = text.lower()
        detected = {}
        
        for category, keywords in self.LOADED_LANGUAGE.items():
            found = [word for word in keywords if word in text_lower]
            if found:
                detected[category] = found
                
        return detected
        
    def suggest_balance_improvements(self, articles: List[Article]) -> List[str]:
        """Suggest improvements for better balance.
        
        Args:
            articles: Current list of articles
            
        Returns:
            List of suggestions
        """
        suggestions = []
        balance_metrics = self.check_collection_balance(articles)
        
        if balance_metrics["balance_score"] < 0.5:
            if balance_metrics["left_percentage"] > 50:
                suggestions.append("Consider adding more center or right-leaning sources for balance")
            elif balance_metrics["right_percentage"] > 50:
                suggestions.append("Consider adding more center or left-leaning sources for balance")
                
        if balance_metrics["diversity_score"] < 0.5:
            suggestions.append("Consider diversifying news sources for broader perspective")
            
        if balance_metrics["center_percentage"] < 20:
            suggestions.append("Add more centrist sources for balanced coverage")
            
        return suggestions
        
    def create_balance_report(self, articles_by_category: Dict[str, List[Article]]) -> str:
        """Create a balance report for all categories.
        
        Args:
            articles_by_category: Dictionary of articles by category
            
        Returns:
            Formatted balance report
        """
        report_lines = [" News Balance Report\n" + "="*40]
        
        for category, articles in articles_by_category.items():
            if not articles:
                continue
                
            metrics = self.check_collection_balance(articles)
            
            report_lines.append(f"\n {category.upper()}")
            report_lines.append(f"  Articles: {metrics['total_articles']}")
            report_lines.append(f"  Sources: {metrics['unique_sources']}")
            report_lines.append(f"  Balance Score: {metrics['balance_score']:.1%}")
            report_lines.append(f"  Distribution:")
            report_lines.append(f"    • Left: {metrics['left_percentage']:.0f}%")
            report_lines.append(f"    • Center: {metrics['center_percentage']:.0f}%")
            report_lines.append(f"    • Right: {metrics['right_percentage']:.0f}%")
            
            suggestions = self.suggest_balance_improvements(articles)
            if suggestions:
                report_lines.append("   Suggestions:")
                for suggestion in suggestions:
                    report_lines.append(f"    - {suggestion}")
                    
        return "\n".join(report_lines)
        
    def filter_extreme_bias(self, articles: List[Article]) -> List[Article]:
        """Filter out articles with extreme bias.
        
        Args:
            articles: List of articles
            
        Returns:
            Filtered list without extreme bias
        """
        return [a for a in articles 
                if a.bias_rating not in [BiasRating.FAR_LEFT, BiasRating.FAR_RIGHT]]