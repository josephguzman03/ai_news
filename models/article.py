from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from enum import Enum

class BiasRating(Enum):
    """Political bias rating for sources."""
    FAR_LEFT = "far_left"
    LEFT = "left"
    CENTER_LEFT = "center_left"
    CENTER = "center"
    CENTER_RIGHT = "center_right"
    RIGHT = "right"
    FAR_RIGHT = "far_right"
    UNKNOWN = "unknown"

@dataclass
class Article:
    """Represents a news article."""
    title: str
    source: str
    url: str
    published_at: datetime
    description: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    category: Optional[str] = None
    has_paywall: bool = False
    bias_rating: BiasRating = BiasRating.UNKNOWN
    credibility_score: float = 0.0
    api_source: str = "unknown"  # Which API it came from
    
    def to_dict(self) -> dict:
        """Convert article to dictionary."""
        return {
            "title": self.title,
            "source": self.source,
            "url": self.url,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "description": self.description,
            "content": self.content,
            "summary": self.summary,
            "category": self.category,
            "has_paywall": self.has_paywall,
            "bias_rating": self.bias_rating.value,
            "credibility_score": self.credibility_score,
            "api_source": self.api_source
        }
    
    def __hash__(self):
        """Make Article hashable for deduplication."""
        return hash((self.title, self.source))
    
    def __eq__(self, other):
        """Check equality based on title and source."""
        if not isinstance(other, Article):
            return False
        return self.title == other.title and self.source == other.source

@dataclass
class NewsCollection:
    """Collection of articles organized by category."""
    articles: dict[str, List[Article]]
    generated_at: datetime
    
    def get_balanced_selection(self, category: str, max_articles: int = 5) -> List[Article]:
        """Get a balanced selection of articles from different perspectives."""
        if category not in self.articles:
            return []
        
        articles = self.articles[category]
        
        # Group by bias
        bias_groups = {
            "left": [],
            "center": [],
            "right": [],
            "unknown": []
        }
        
        for article in articles:
            if "left" in article.bias_rating.value:
                bias_groups["left"].append(article)
            elif "right" in article.bias_rating.value:
                bias_groups["right"].append(article)
            elif "center" in article.bias_rating.value:
                bias_groups["center"].append(article)
            else:
                bias_groups["unknown"].append(article)
        
        # Build balanced selection
        balanced = []
        
        # Prioritize center sources
        balanced.extend(bias_groups["center"][:2])
        
        # Add from left and right equally
        left_count = min(len(bias_groups["left"]), (max_articles - len(balanced)) // 2)
        right_count = min(len(bias_groups["right"]), (max_articles - len(balanced)) // 2)
        
        balanced.extend(bias_groups["left"][:left_count])
        balanced.extend(bias_groups["right"][:right_count])
        
        # Fill remaining with unknown or any available
        remaining = max_articles - len(balanced)
        if remaining > 0:
            balanced.extend(bias_groups["unknown"][:remaining])
        
        # If still need more, add from any group
        if len(balanced) < max_articles:
            all_remaining = []
            for group in bias_groups.values():
                all_remaining.extend([a for a in group if a not in balanced])
            balanced.extend(all_remaining[:max_articles - len(balanced)])
        
        return balanced[:max_articles]