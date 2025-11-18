from datetime import datetime, timedelta
from collections import Counter
import numpy as np
import math


class AdvancedStoryScorer:
    
    def __init__(self, reference_time=None):
        """Initialize scorer."""
        self.reference_time = reference_time or datetime.now()
    
    def score_cluster(self, cluster):
        """Calculate comprehensive score for a cluster."""
        articles = cluster.get('articles', [])
        analyses = cluster.get('analysis', [])
        
        if not articles:
            return {'total': 0.0}
        
        # Component scores
        cross_source = self._score_cross_source(articles)
        recency = self._score_recency(articles)
        importance = self._score_importance(articles, analyses)
        engagement = self._score_engagement(articles)
        
        # Weighted total (0-100)
        total = (
            cross_source * 0.35 +  # Cross-source coverage
            recency * 0.25 +       # Recency
            importance * 0.25 +    # Story importance
            engagement * 0.15      # Social engagement
        )
        
        return {
            'total': round(total, 2),
            'cross_source': round(cross_source, 2),
            'recency': round(recency, 2),
            'importance': round(importance, 2),
            'engagement': round(engagement, 2)
        }
    
    def _score_cross_source(self, articles):
        unique_sources = len(set(a.get('source_api', '') for a in articles))
        
        score_map = {
            1: 20,
            2: 45,
            3: 70
        }
        
        return score_map.get(unique_sources, 100)
    
    def _score_recency(self, articles):
        most_recent = None
        
        for article in articles:
            published_str = article.get('published_at')
            if not published_str:
                continue
            
            try:
                published = datetime.fromisoformat(published_str.replace('Z', '+00:00'))
                published_naive = published.replace(tzinfo=None)
                
                if most_recent is None or published_naive > most_recent:
                    most_recent = published_naive
            except (ValueError, AttributeError):
                continue
        
        if most_recent is None:
            return 5
        
        age_hours = (self.reference_time - most_recent).total_seconds() / 3600
        
        # Exponential decay
        if age_hours < 3:
            return 100
        elif age_hours < 6:
            return 85
        elif age_hours < 12:
            return 65
        elif age_hours < 24:
            return 40
        elif age_hours < 48:
            return 20
        else:
            return 5
    
    def _score_importance(self, articles, analyses):
        if not analyses:
            return 50
        
        # Count unique entities across all articles in cluster
        all_entities = set()
        for analysis in analyses:
            entities = analysis.get('entities', {})
            for entity_type, entity_set in entities.items():
                # Weight important entity types more
                if entity_type in ['PERSON', 'ORG', 'GPE', 'NORP', 'EVENT']:
                    all_entities.update(entity_set)
        
        # More entities = more important story
        entity_score = min(100, len(all_entities) * 10)
        
        # Keyword diversity
        all_keywords = set()
        for analysis in analyses:
            keywords = analysis.get('keywords', [])
            all_keywords.update(keywords)
        
        keyword_score = min(100, len(all_keywords) * 8)
        
        # Average article length (longer = more substantial)
        avg_length = np.mean([
            len(a.get('full_text') or a.get('description') or '')
            for a in articles
        ])
        length_score = min(100, avg_length / 20)  # ~2000 chars = 100
        
        # Combine
        importance = (entity_score * 0.5 + keyword_score * 0.3 + length_score * 0.2)
        
        return min(100, importance)
    
    def _score_engagement(self, articles):
        reddit_articles = [a for a in articles if a.get('source_api') == 'Reddit']
        
        if not reddit_articles:
            return 50  # Neutral
        
        total_score = 0
        for article in reddit_articles:
            metadata = article.get('metadata', {})
            upvotes = metadata.get('upvotes', 0)
            comments = metadata.get('comments', 0)
            
            if upvotes > 0:
                total_score += min(100, 30 + (math.log10(upvotes) * 20))
            if comments > 0:
                total_score += min(50, 10 + (math.log10(comments) * 10))
        
        avg_score = total_score / len(reddit_articles)
        return min(100, round(avg_score, 2))
    
    def determine_category(self, cluster):
        articles = cluster.get('articles', [])
        
        if not articles:
            return 'unknown'
        
        interest_counts = Counter(a.get('interest', 'unknown') for a in articles)
        return interest_counts.most_common(1)[0][0]
    
    def is_breaking_news(self, cluster, hours_threshold=6):
        articles = cluster.get('articles', [])
        threshold_time = self.reference_time - timedelta(hours=hours_threshold)
        
        for article in articles:
            published_str = article.get('published_at')
            if not published_str:
                continue
            
            try:
                published = datetime.fromisoformat(published_str.replace('Z', '+00:00'))
                published_naive = published.replace(tzinfo=None)
                
                if published_naive >= threshold_time:
                    return True
            except (ValueError, AttributeError):
                continue
        
        return False