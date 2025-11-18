"""
Phase 3: Score and rank clusters by importance.

Input: data/YYYYMMDD_clustered.json
Output: data/YYYYMMDD_ranked.json
"""

import json
import os
from datetime import datetime
from collections import defaultdict

from analysis import AdvancedStoryScorer


def get_latest_file(pattern):
    """Get most recent file matching pattern."""
    files = [f for f in os.listdir("data") if pattern in f]
    if not files:
        return None
    return os.path.join("data", sorted(files)[-1])


def main():
    print("\n" + "="*60)
    print("PHASE 3: RANKING CLUSTERS")
    print("="*60 + "\n")
    
    # Load clustered data
    filepath = get_latest_file("_clustered.json")
    if not filepath:
        print("  No clustered.json found. Run cluster.py first.")
        return
    
    print(f"  Loading: {filepath}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    clusters = data.get('clusters', [])
    print(f"  Loaded {len(clusters)} clusters\n")
    
    # Score using existing analysis module
    scorer = AdvancedStoryScorer()
    
    print("  Scoring clusters...")
    
    for cluster in clusters:
        scores = scorer.score_cluster(cluster)
        cluster['score'] = scores['total']
        cluster['score_breakdown'] = scores
        cluster['category'] = scorer.determine_category(cluster)
        cluster['is_breaking'] = scorer.is_breaking_news(cluster)
    
    # Organize by category
    by_category = defaultdict(list)
    breaking = []
    
    for cluster in clusters:
        category = cluster.get('category', 'general')
        by_category[category].append(cluster)
        
        if cluster['is_breaking']:
            breaking.append(cluster)
    
    # Sort each category by score
    ranked = {}
    for category, cat_clusters in by_category.items():
        ranked[category] = sorted(cat_clusters, key=lambda x: x['score'], reverse=True)
    
    # Add breaking news
    ranked['breaking_news'] = sorted(breaking, key=lambda x: x['score'], reverse=True)
    
    # Stats
    print(f"\n  Ranked {len(clusters)} clusters")
    print(f"\n  By category:")
    for category in sorted(ranked.keys()):
        cat_clusters = ranked[category]
        if cat_clusters:
            top_score = cat_clusters[0]['score']
            print(f"   {category}: {len(cat_clusters)} (top: {top_score})")
    
    # Save output (remove analysis data to reduce size)
    today = datetime.now().strftime('%Y%m%d')
    output_path = f"data/{today}_ranked.json"
    
    # Clean clusters (remove heavy analysis data)
    clean_ranked = {}
    for category, cat_clusters in ranked.items():
        clean_ranked[category] = []
        for cluster in cat_clusters:
            clean_cluster = {k: v for k, v in cluster.items() if k != 'analysis'}
            clean_ranked[category].append(clean_cluster)
    
    output = {
        'metadata': {
            'phase': 'ranked',
            'timestamp': datetime.now().isoformat(),
            'total_clusters': len(clusters),
            'categories': len(ranked),
            'breaking_news_count': len(breaking)
        },
        'ranked_stories': clean_ranked
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    # Show top stories
    print("\n" + "="*60)
    print("TOP 5 STORIES")
    print("="*60)
    
    all_sorted = sorted(clusters, key=lambda x: x['score'], reverse=True)
    for i, cluster in enumerate(all_sorted[:5], 1):
        title = cluster['articles'][0].get('title', 'No title')[:50]
        print(f"\n{i}. [{cluster['category']}] {cluster['score']} - {title}...")
    
    print("\n" + "="*60)
    print("PHASE 3 COMPLETE")
    print("="*60)
    print(f"\n  Clusters ranked: {len(clusters)}")
    print(f"  Breaking news: {len(breaking)}")
    print(f"  Saved: {output_path}")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()