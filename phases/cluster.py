"""
Phase 2: Cluster similar articles together.

Input: data/YYYYMMDD_collected.json
Output: data/YYYYMMDD_clustered.json
"""

import json
import os
import numpy as np
from datetime import datetime

from analysis import MultiSignalClusterer


def get_latest_file(pattern):
    """Get most recent file matching pattern."""
    files = [f for f in os.listdir("data") if pattern in f]
    if not files:
        return None
    return os.path.join("data", sorted(files)[-1])


def main():
    print("\n" + "="*60)
    print("PHASE 2: CLUSTERING ARTICLES")
    print("="*60 + "\n")
    
    # Load collected data
    filepath = get_latest_file("_collected.json")
    if not filepath:
        print("  No collected.json found. Run collect.py first.")
        return
    
    print(f" Loading: {filepath}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    articles = data.get('articles', [])
    print(f"  Loaded {len(articles)} articles\n")
    
    # Deduplicate by URL
    seen_urls = set()
    unique_articles = []
    for article in articles:
        url = article.get('url', '')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_articles.append(article)
    
    if len(unique_articles) < len(articles):
        print(f"  Removed {len(articles) - len(unique_articles)} duplicates")
    
    articles = unique_articles
    
    # Cluster using existing analysis module
    clusterer = MultiSignalClusterer()
    clusters = clusterer.cluster_articles(articles, min_similarity=0.4)
    
    # Stats
    multi_source = sum(1 for c in clusters if c['article_count'] > 1)
    
    print(f"\n  Created {len(clusters)} clusters")
    print(f"   Multi-source: {multi_source}")
    print(f"   Single-source: {len(clusters) - multi_source}")
    
    # Convert sets to lists for JSON serialization
    for cluster in clusters:
        if 'analysis' in cluster:
            for analysis in cluster['analysis']:
                if 'entities' in analysis:
                    # Convert entity sets to lists
                    analysis['entities'] = {
                        k: list(v) if isinstance(v, set) else v 
                        for k, v in analysis['entities'].items()
                    }
                if 'embedding' in analysis:
                    # Convert numpy array to list
                    if isinstance(analysis['embedding'], np.ndarray):
                        analysis['embedding'] = analysis['embedding'].tolist()
    
    # Save output
    today = datetime.now().strftime('%Y%m%d')
    output_path = f"data/{today}_clustered.json"
    
    output = {
        'metadata': {
            'phase': 'clustered',
            'timestamp': datetime.now().isoformat(),
            'total_articles': len(articles),
            'total_clusters': len(clusters),
            'multi_source_clusters': multi_source
        },
        'clusters': clusters
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    print("\n" + "="*60)
    print("PHASE 2 COMPLETE")
    print("="*60)
    print(f"\n  Clusters: {len(clusters)}")
    print(f"  Multi-source: {multi_source}")
    print(f"  Saved: {output_path}")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()