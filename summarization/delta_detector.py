import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer


class DeltaDetector:
    """Delta detection with tiered analysis."""
    
    def __init__(self):
        """Initialize delta detector."""
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def _calculate_entity_overlap(self, cluster):
        """
        Quick check: Calculate entity overlap across sources.
        High overlap = consensus, low overlap = divergence.
        """
        analyses = cluster.get('analysis', [])
        
        if len(analyses) <= 1:
            return 1.0  # Single source = full consensus
        
        # Collect all entities from each source
        source_entities = []
        for analysis in analyses:
            entities = set()
            for entity_type, entity_set in analysis.get('entities', {}).items():
                # Only count important entity types
                if entity_type in ['PERSON', 'ORG', 'GPE', 'NORP', 'EVENT']:
                    entities.update(entity_set)
            source_entities.append(entities)
        
        if not any(source_entities):
            return 1.0  # No entities = default to consensus
        
        # Calculate pairwise overlaps
        overlaps = []
        for i in range(len(source_entities)):
            for j in range(i + 1, len(source_entities)):
                set1, set2 = source_entities[i], source_entities[j]
                if not set1 and not set2:
                    overlaps.append(1.0)
                elif not set1 or not set2:
                    overlaps.append(0.0)
                else:
                    intersection = len(set1 & set2)
                    union = len(set1 | set2)
                    overlaps.append(intersection / union if union > 0 else 0.0)
        
        return np.mean(overlaps) if overlaps else 1.0
    
    def _find_unique_sentences(self, summaries):
        """
        Medium check: Find sentences that are unique to each source.
        Uses sentence embeddings for semantic comparison.
        """
        if len(summaries) <= 1:
            return []
        
        # Extract sentences from each summary
        source_sentences = []
        for summary_data in summaries:
            text = summary_data['summary']
            sentences = text.replace('! ', '!|').replace('? ', '?|').replace('. ', '.|').split('|')
            sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
            source_sentences.append({
                'source': summary_data['source'],
                'sentences': sentences
            })
        
        # Generate embeddings for all sentences
        all_sentences = []
        sentence_sources = []
        for source_data in source_sentences:
            for sent in source_data['sentences']:
                all_sentences.append(sent)
                sentence_sources.append(source_data['source'])
        
        if not all_sentences:
            return []
        
        embeddings = self.sentence_model.encode(all_sentences)
        
        # Find unique sentences (low similarity to other sources)
        unique_sentences = []
        for i, (sent, source) in enumerate(zip(all_sentences, sentence_sources)):
            # Compare to sentences from other sources
            other_indices = [
                j for j, s in enumerate(sentence_sources)
                if s != source
            ]
            
            if not other_indices:
                continue
            
            # Calculate max similarity to other sources
            similarities = cosine_similarity(
                [embeddings[i]],
                embeddings[other_indices]
            )[0]
            max_similarity = np.max(similarities)
            
            # If max similarity < 0.7, it's unique to this source
            if max_similarity < 0.7:
                unique_sentences.append({
                    'source': source,
                    'sentence': sent,
                    'uniqueness': 1.0 - max_similarity
                })
        
        return unique_sentences
    
    def _advanced_semantic_comparison(self, summaries):
        """
        Deep check: Full semantic comparison for top stories.
        Identifies key topics and how sources differ.
        """
        if len(summaries) <= 1:
            return {
                'consensus_level': 'high',
                'key_differences': [],
                'unique_topics': []
            }
        
        # Extract keywords using TF-IDF
        texts = [s['summary'] for s in summaries]
        sources = [s['source'] for s in summaries]
        
        # TF-IDF to find important words per source
        vectorizer = TfidfVectorizer(max_features=10, stop_words='english')
        try:
            tfidf_matrix = vectorizer.fit_transform(texts)
            feature_names = vectorizer.get_feature_names_out()
            
            # Get top keywords per source
            source_keywords = {}
            for i, source in enumerate(sources):
                scores = tfidf_matrix[i].toarray()[0]
                top_indices = scores.argsort()[-5:][::-1]
                keywords = [feature_names[idx] for idx in top_indices if scores[idx] > 0]
                source_keywords[source] = keywords
            
            # Find unique keywords (appear in only one source)
            all_keywords = set()
            for keywords in source_keywords.values():
                all_keywords.update(keywords)
            
            unique_topics = []
            for source, keywords in source_keywords.items():
                unique = [
                    kw for kw in keywords
                    if sum(1 for kws in source_keywords.values() if kw in kws) == 1
                ]
                if unique:
                    unique_topics.append({
                        'source': source,
                        'topics': unique
                    })
            
            # Determine consensus level
            shared_keywords = set(source_keywords[sources[0]])
            for keywords in source_keywords.values():
                shared_keywords &= set(keywords)
            
            consensus_level = 'high' if len(shared_keywords) >= 2 else 'medium' if len(shared_keywords) == 1 else 'low'
            
            return {
                'consensus_level': consensus_level,
                'shared_topics': list(shared_keywords),
                'unique_topics': unique_topics
            }
        
        except Exception:
            return {
                'consensus_level': 'unknown',
                'key_differences': [],
                'unique_topics': []
            }
    
    def detect_deltas(self, cluster, summaries, importance_rank):
        """
        Tiered delta detection based on story importance.
        
        Returns delta analysis with perspective differences.
        """
        # Quick check for all stories
        entity_overlap = self._calculate_entity_overlap(cluster)
        
        if entity_overlap > 0.8:
            # High consensus - no need for deeper analysis
            result = {
                'type': 'high_consensus',
                'entity_overlap': round(entity_overlap, 2),
                'analysis': 'All sources report similar facts and entities.',
                'unique_perspectives': []
            }
        
        elif importance_rank <= 30:
            # Medium check for top 30 stories
            unique_sentences = self._find_unique_sentences(summaries)
            
            result = {
                'type': 'medium_divergence',
                'entity_overlap': round(entity_overlap, 2),
                'unique_perspectives': [
                    {
                        'source': sent['source'],
                        'unique_point': sent['sentence'],
                        'uniqueness_score': round(sent['uniqueness'], 2)
                    }
                    for sent in unique_sentences[:5]  # Top 5 most unique
                ]
            }
        
        elif importance_rank <= 5:
            # Deep check for top 5 stories
            unique_sentences = self._find_unique_sentences(summaries)
            semantic_analysis = self._advanced_semantic_comparison(summaries)
            
            result = {
                'type': 'advanced_analysis',
                'entity_overlap': round(entity_overlap, 2),
                'consensus_level': semantic_analysis['consensus_level'],
                'shared_topics': semantic_analysis.get('shared_topics', []),
                'unique_perspectives': [
                    {
                        'source': sent['source'],
                        'unique_point': sent['sentence'],
                        'uniqueness_score': round(sent['uniqueness'], 2)
                    }
                    for sent in unique_sentences[:5]
                ],
                'source_specific_topics': semantic_analysis.get('unique_topics', [])
            }
        
        else:
            # Lower priority - skip detailed analysis
            result = {
                'type': 'quick_check',
                'entity_overlap': round(entity_overlap, 2)
            }
        
        return result