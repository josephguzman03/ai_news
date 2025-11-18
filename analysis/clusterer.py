import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import DBSCAN
from difflib import SequenceMatcher
from collections import defaultdict

from .article_analyzer import AdvancedArticleAnalyzer


class MultiSignalClusterer:
    
    def __init__(self):
        """Initialize clusterer."""
        self.analyzer = AdvancedArticleAnalyzer()
    
    def calculate_entity_similarity(self, entities1, entities2):
        """Calculate similarity based on shared entities."""
        if not entities1 or not entities2:
            return 0.0
        
        # Entity type weights (importance)
        weights = {
            'PERSON': 2.0,      # People mentioned
            'ORG': 2.0,         # Organizations
            'GPE': 1.5,         # Countries, cities
            'NORP': 1.5,        # Nationalities, groups
            'EVENT': 1.5,       # Named events
            'PRODUCT': 1.0,     # Products
            'LOC': 1.0,         # Locations
            'FAC': 0.8,         # Facilities
            'DATE': 0.3,        # Dates (less important)
            'TIME': 0.3,        # Times
            'MONEY': 0.5        # Money amounts
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        # Compare each entity type
        all_types = set(entities1.keys()) | set(entities2.keys())
        
        for entity_type in all_types:
            set1 = entities1.get(entity_type, set())
            set2 = entities2.get(entity_type, set())
            
            if not set1 and not set2:
                continue
            
            # Jaccard similarity for this type
            intersection = len(set1 & set2)
            union = len(set1 | set2)
            
            if union > 0:
                jaccard = intersection / union
                weight = weights.get(entity_type, 1.0)
                
                total_score += jaccard * weight
                total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        return total_score / total_weight
    
    def calculate_keyword_similarity(self, keywords1, keywords2):
        if not keywords1 or not keywords2:
            return 0.0
        
        set1 = set(keywords1)
        set2 = set(keywords2)
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    def calculate_title_similarity(self, title1, title2):
        if not title1 or not title2:
            return 0.0
        
        # Normalize titles
        t1 = title1.lower().strip()
        t2 = title2.lower().strip()
        
        # Use SequenceMatcher for fuzzy matching
        ratio = SequenceMatcher(None, t1, t2).ratio()
        
        return ratio
    
    def calculate_combined_similarity(self, article1, article2, analysis1, analysis2):
        # Embedding similarity (cosine)
        emb_sim = cosine_similarity(
            [analysis1['embedding']],
            [analysis2['embedding']]
        )[0][0]
        
        # Entity similarity
        ent_sim = self.calculate_entity_similarity(
            analysis1['entities'],
            analysis2['entities']
        )
        
        # Keyword similarity
        kw_sim = self.calculate_keyword_similarity(
            analysis1['keywords'],
            analysis2['keywords']
        )
        
        # Title similarity
        title_sim = self.calculate_title_similarity(
            article1.get('title', ''),
            article2.get('title', '')
        )
        
        # Weighted combination
        combined = (
            emb_sim * 0.40 +
            ent_sim * 0.30 +
            kw_sim * 0.20 +
            title_sim * 0.10
        )
        
        return combined
    
    def cluster_articles(self, articles, min_similarity=0.4, min_samples=1):
        print(f"\nAnalyzing {len(articles)} articles...")
        
        # Analyze all articles
        analyses = []
        for i, article in enumerate(articles):
            if i % 20 == 0:
                print(f"   Progress: {i}/{len(articles)}")
            analysis = self.analyzer.analyze_article(article)
            analyses.append(analysis)
        
        print(f"Analysis complete\n")
        
        print(f"Computing similarity matrix...")
        
        # Build similarity matrix
        n = len(articles)
        similarity_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(i+1, n):
                sim = self.calculate_combined_similarity(
                    articles[i], articles[j],
                    analyses[i], analyses[j]
                )
                similarity_matrix[i][j] = sim
                similarity_matrix[j][i] = sim
        
        print(f"Similarity matrix computed\n")
        
        print(f"Clustering with DBSCAN (eps={1-min_similarity}, min_samples={min_samples})...")
        
        # Convert similarity to distance for DBSCAN
        distance_matrix = 1 - similarity_matrix
        
        # Clip to ensure non-negative (handle floating point precision issues)
        distance_matrix = np.clip(distance_matrix, 0, None)
        
        # Cluster with DBSCAN
        clustering = DBSCAN(
            eps=1-min_similarity,
            min_samples=min_samples,
            metric='precomputed'
        )
        labels = clustering.fit_predict(distance_matrix)
        
        # Group articles by cluster
        clusters_dict = defaultdict(list)
        for idx, label in enumerate(labels):
            clusters_dict[label].append(idx)
        
        # Convert to cluster format
        clusters = []
        cluster_id = 0
        
        for label, indices in sorted(clusters_dict.items()):
            # Skip noise points (label = -1) if they exist
            if label == -1:
                # Create individual clusters for noise points
                for idx in indices:
                    clusters.append({
                        'cluster_id': cluster_id,
                        'article_count': 1,
                        'articles': [articles[idx]],
                        'analysis': [analyses[idx]]
                    })
                    cluster_id += 1
            else:
                # Regular cluster
                cluster_articles = [articles[idx] for idx in indices]
                cluster_analyses = [analyses[idx] for idx in indices]
                
                clusters.append({
                    'cluster_id': cluster_id,
                    'article_count': len(cluster_articles),
                    'articles': cluster_articles,
                    'analysis': cluster_analyses
                })
                cluster_id += 1
        
        # Deduplicate articles within each cluster
        print(f"Deduplicating articles within clusters...")
        deduplicated_clusters = []
        total_removed = 0
        
        for cluster in clusters:
            original_count = cluster['article_count']
            deduplicated = self._deduplicate_cluster(cluster)
            removed = original_count - deduplicated['article_count']
            total_removed += removed
            deduplicated_clusters.append(deduplicated)
        
        if total_removed > 0:
            print(f"   Removed {total_removed} duplicate articles")
        
        print(f"Created {len(deduplicated_clusters)} clusters\n")
    
        return deduplicated_clusters
    
    def _deduplicate_cluster(self, cluster):
        articles = cluster.get('articles', [])
        analyses = cluster.get('analysis', [])
        
        if len(articles) <= 1:
            return cluster
        
        # Track seen URLs
        seen_urls = set()
        unique_articles = []
        unique_analyses = []
        
        for i, article in enumerate(articles):
            url = article.get('url', '')
            
            # Skip if no URL or already seen
            if not url or url in seen_urls:
                continue
            
            seen_urls.add(url)
            unique_articles.append(article)
            
            # Add corresponding analysis if available
            if i < len(analyses):
                unique_analyses.append(analyses[i])
        
        # Update cluster
        return {
            'cluster_id': cluster['cluster_id'],
            'article_count': len(unique_articles),
            'articles': unique_articles,
            'analysis': unique_analyses
        }