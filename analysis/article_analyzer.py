import os
from collections import defaultdict
import numpy as np
from sentence_transformers import SentenceTransformer
import spacy
from rake_nltk import Rake


class AdvancedArticleAnalyzer:
    def __init__(self):
        """Initialize NLP models."""
        print("Loading NLP models...")
        
        # Sentence transformer for embeddings
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # spaCy for NER (using medium model for better accuracy)
        try:
            self.nlp = spacy.load('en_core_web_md')
            print("Loaded spaCy en_core_web_md")
        except OSError:
            print("en_core_web_md not found, downloading...")
            os.system('python -m spacy download en_core_web_md')
            self.nlp = spacy.load('en_core_web_md')
        
        # RAKE for keyword extraction
        self.rake = Rake()
        
        print("All models loaded successfully\n")
    
    def extract_entities(self, text, max_length=100000):
        if not text:
            return {}
        
        # Truncate if needed (spaCy has length limits)
        text = text[:max_length]
        
        # Process with spaCy
        doc = self.nlp(text)
        
        # Group entities by type
        entities = defaultdict(set)
        for ent in doc.ents:
            # Normalize: lowercase, strip whitespace
            normalized = ent.text.lower().strip()
            if len(normalized) > 2:  # Skip very short entities
                entities[ent.label_].add(normalized)
        
        return dict(entities)
    
    def extract_keywords(self, text, top_n=10):
        if not text:
            return []
        
        # Extract keywords
        self.rake.extract_keywords_from_text(text)
        keywords = self.rake.get_ranked_phrases()[:top_n]
        
        # Normalize
        keywords = [kw.lower().strip() for kw in keywords]
        
        return keywords
    
    def generate_embedding(self, text, max_chars=5000):
        if not text:
            text = "empty"
        
        # Truncate for efficiency (first 5000 chars captures most content)
        text = text[:max_chars]
        
        embedding = self.embedding_model.encode(text, show_progress_bar=False)
        return embedding
    
    def analyze_article(self, article):
        # Get text content (prefer full_text, fallback to title + description)
        full_text = article.get('full_text', '')
        title = article.get('title', '')
        description = article.get('description', '')
        
        # Use full_text if available, otherwise combine title + description
        if full_text and len(full_text) > 100:
            primary_text = full_text
            embedding_text = full_text[:5000]  # First 5000 chars for embedding
        else:
            primary_text = f"{title}. {description}"
            embedding_text = primary_text
        
        # Extract features
        entities = self.extract_entities(primary_text)
        keywords = self.extract_keywords(primary_text)
        embedding = self.generate_embedding(embedding_text)
        
        return {
            'entities': entities,
            'keywords': keywords,
            'embedding': embedding,
            'primary_text': primary_text[:500]  
        }