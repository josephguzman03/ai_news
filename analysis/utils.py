"""
Utilities - File I/O and helper functions
Loading, saving, organizing, and printing functions.
"""

import json
import os
from datetime import datetime
from collections import defaultdict
import numpy as np

from .scorer import AdvancedStoryScorer


def load_latest_combined_file():
    """Load the most recent combined JSON file."""
    combined_dir = "data/combined"
    
    if not os.path.exists(combined_dir):
        print(f"❌ Directory not found: {combined_dir}")
        return None, None
    
    files = [f for f in os.listdir(combined_dir) if f.endswith('.json')]
    
    if not files:
        print(f"❌ No JSON files found in {combined_dir}")
        return None, None
    
    latest_file = sorted(files)[-1]
    filepath = os.path.join(combined_dir, latest_file)
    
    print(f"📂 Loading: {filepath}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    articles = data.get('articles', [])
    print(f"✅ Loaded {len(articles)} articles")
    
    # Deduplicate articles by URL
    seen_urls = set()
    unique_articles = []
    duplicates = 0
    
    for article in articles:
        url = article.get('url', '')
        if not url or url in seen_urls:
            duplicates += 1
            continue
        seen_urls.add(url)
        unique_articles.append(article)
    
    if duplicates > 0:
        print(f"🧹 Removed {duplicates} duplicate articles (same URL)")
        data['articles'] = unique_articles
    
    print(f"📊 Processing {len(unique_articles)} unique articles\n")
    
    return data, filepath


def organize_by_category(clusters):
    """Organize clusters by category and rank by score."""
    print("📊 Organizing stories by category...")
    
    scorer = AdvancedStoryScorer()
    
    # Score all clusters (deduplication already done during clustering)
    for cluster in clusters:
        scores = scorer.score_cluster(cluster)
        cluster['score'] = scores['total']
        cluster['score_breakdown'] = scores
        cluster['category'] = scorer.determine_category(cluster)
        cluster['is_breaking'] = scorer.is_breaking_news(cluster)
    
    # Organize by category
    by_category = defaultdict(list)
    
    for cluster in clusters:
        category = cluster['category']
        by_category[category].append(cluster)
        
        if cluster['is_breaking']:
            by_category['breaking_news'].append(cluster)
    
    # Sort each category by score
    for category in by_category:
        by_category[category].sort(key=lambda x: x['score'], reverse=True)
    
    print(f"✅ Organized into {len(by_category)} categories\n")
    
    return dict(by_category)


def save_ranked_stories(ranked_stories, original_filepath):
    """Save ranked stories to JSON."""
    output_dir = "data/ranked"
    os.makedirs(output_dir, exist_ok=True)
    
    original_filename = os.path.basename(original_filepath)
    timestamp = original_filename.split('_combined')[0]
    output_filename = f"{timestamp}_advanced_ranked_stories.json"
    output_path = os.path.join(output_dir, output_filename)
    
    # Calculate stats
    total_stories = sum(len(stories) for stories in ranked_stories.values())
    
    # Prepare output (remove analysis data to reduce file size)
    output_stories = {}
    for category, clusters in ranked_stories.items():
        output_stories[category] = []
        for cluster in clusters:
            # Remove heavy analysis data
            clean_cluster = {k: v for k, v in cluster.items() if k != 'analysis'}
            output_stories[category].append(clean_cluster)
    
    output_data = {
        'metadata': {
            'source_file': original_filename,
            'total_stories': total_stories,
            'categories_with_stories': len(ranked_stories),
            'processing_timestamp': datetime.now().isoformat(),
            'version': 'Phase 3 - Advanced Clustering & Scoring',
            'features': [
                'Named Entity Recognition (spaCy)',
                'Keyword Extraction (RAKE)',
                'Full-text content analysis',
                'Multi-signal similarity (embeddings + entities + keywords + titles)',
                'DBSCAN clustering',
                'Advanced scoring (cross-source + recency + importance + engagement)',
                'URL deduplication'
            ]
        },
        'ranked_stories': output_stories
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved ranked stories to: {output_path}\n")
    return output_path


def print_summary(ranked_stories):
    """Print comprehensive summary."""
    print("="*80)
    print("PHASE 3: ADVANCED CLUSTERING & SCORING SUMMARY")
    print("="*80)
    
    total_stories = sum(len(stories) for stories in ranked_stories.values())
    
    print(f"\n📊 Total Stories: {total_stories}")
    print(f"📁 Categories: {len(ranked_stories)}")
    
    # Score distribution
    all_scores = [c['score'] for clusters in ranked_stories.values() for c in clusters]
    if all_scores:
        print(f"\n📈 Score Distribution:")
        print(f"   Highest: {max(all_scores):.1f}")
        print(f"   Average: {np.mean(all_scores):.1f}")
        print(f"   Lowest: {min(all_scores):.1f}")
        print(f"   Std Dev: {np.std(all_scores):.1f}")
    
    # Category breakdown
    print(f"\n📂 Stories per category:")
    for category in sorted(ranked_stories.keys()):
        stories = ranked_stories[category]
        if stories:
            top_score = stories[0]['score']
            avg_sources = np.mean([s['article_count'] for s in stories])
            print(f"   {category:20s}: {len(stories):3d} stories (top: {top_score:.1f}, avg sources: {avg_sources:.1f})")
    
    # Top stories
    print(f"\n🏆 Top 5 stories overall:")
    all_stories = [(c, cat) for cat, clusters in ranked_stories.items() for c in clusters]
    all_stories.sort(key=lambda x: x[0]['score'], reverse=True)
    
    for i, (story, category) in enumerate(all_stories[:5], 1):
        first_article = story['articles'][0]
        title = first_article['title'][:65]
        score = story['score']
        breakdown = story['score_breakdown']
        sources = len(set(a['source_api'] for a in story['articles']))
        
        print(f"\n   {i}. [{category.upper()}] Score: {score:.1f}")
        print(f"      {title}...")
        print(f"      Coverage: {story['article_count']} articles from {sources} sources")
        print(f"      Breakdown: Cross-source={breakdown['cross_source']:.0f}, "
              f"Recency={breakdown['recency']:.0f}, "
              f"Importance={breakdown['importance']:.0f}, "
              f"Engagement={breakdown['engagement']:.0f}")
    
    print("\n" + "="*80)