"""
Phase 4.a: Generate summaries for top stories.

Input: data/YYYYMMDD_ranked.json
Output: data/YYYYMMDD_summaries.json
"""

import json
import os
import torch
from datetime import datetime
from collections import defaultdict
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from sentence_transformers import SentenceTransformer


def get_latest_file(pattern):
    """Get most recent file matching pattern."""
    files = [f for f in os.listdir("data") if pattern in f]
    if not files:
        return None
    return os.path.join("data", sorted(files)[-1])


def split_sentences(text):
    """Simple sentence splitter."""
    if not text:
        return []
    sentences = text.replace('! ', '!|').replace('? ', '?|').replace('. ', '.|').split('|')
    return [s.strip() for s in sentences if len(s.strip()) > 20]


class Summarizer:
    def __init__(self):
        print("   Loading models...")
        
        # Device
        if torch.backends.mps.is_available():
            self.device = torch.device("mps")
        else:
            self.device = torch.device("cpu")
        
        # DistilBART
        model_name = "sshleifer/distilbart-cnn-12-6"
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        self.model = self.model.to(self.device)
        self.model.eval()
        
        print("   Models loaded\n")
    
    def extractive(self, text, num_sentences=3):
        """Fast extractive summary."""
        sentences = split_sentences(text)
        return ' '.join(sentences[:num_sentences])
    
    def abstractive(self, text, max_length=130, min_length=30):
        """DistilBART abstractive summary."""
        if not text:
            return ""
        
        inputs = self.tokenizer(text, max_length=1024, truncation=True, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            summary_ids = self.model.generate(
                inputs["input_ids"],
                max_length=max_length,
                min_length=min_length,
                num_beams=4,
                length_penalty=2.0,
                early_stopping=True
            )
        
        return self.tokenizer.decode(summary_ids[0], skip_special_tokens=True)
    
    def summarize(self, article, rank):
        """Summarize article based on importance rank."""
        full_text = article.get('full_text', '')
        description = article.get('description', '')
        text = full_text if full_text and len(full_text) > 200 else description
        
        if not text:
            return "No summary available.", "none"
        
        # Tier 1: Top 10 - DistilBART
        if rank <= 10:
            return self.abstractive(text), "distilbart"
        
        # Tier 2: Top 30 - Extractive
        elif rank <= 30:
            return self.extractive(text, 3), "extractive"
        
        # Tier 3: Rest
        else:
            if description and len(description) > 50:
                return description, "description"
            return self.extractive(text, 2), "extractive_brief"


def filter_top_stories(ranked_stories, top_n=5):
    """Get top N stories per category."""
    top_stories = []
    
    categories = [cat for cat in ranked_stories.keys() if cat != 'breaking_news']
    
    for category in categories:
        stories = ranked_stories.get(category, [])
        for rank, story in enumerate(stories[:top_n], 1):
            top_stories.append({
                'category': category,
                'cluster': story,
                'category_rank': rank
            })
    
    # Sort by score for global rank
    top_stories.sort(key=lambda x: x['cluster']['score'], reverse=True)
    
    for i, item in enumerate(top_stories, 1):
        item['global_rank'] = i
    
    return top_stories


def main():
    print("\n" + "="*60)
    print("PHASE 4: SUMMARIZING STORIES")
    print("="*60 + "\n")
    
    # Load ranked data
    filepath = get_latest_file("_ranked.json")
    if not filepath:
        print("  No ranked.json found. Run rank.py first.")
        return
    
    print(f"  Loading: {filepath}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    ranked_stories = data.get('ranked_stories', {})
    
    # Filter top stories
    top_stories = filter_top_stories(ranked_stories, top_n=5)
    print(f"  Processing {len(top_stories)} stories\n")
    
    # Initialize summarizer
    summarizer = Summarizer()
    
    # Process stories
    results = []
    methods = defaultdict(int)
    
    for item in top_stories:
        cluster = item['cluster']
        rank = item['global_rank']
        
        title = cluster['articles'][0].get('title', '')[:50]
        print(f"   [{rank}/{len(top_stories)}] {title}...")
        
        # Summarize each article
        article_summaries = []
        for article in cluster['articles']:
            summary, method = summarizer.summarize(article, rank)
            methods[method] += 1
            
            article_summaries.append({
                'source': article.get('source_api', 'Unknown'),
                'url': article.get('url', ''),
                'title': article.get('title', ''),
                'summary': summary,
                'method': method
            })
        
        # Unified summary for top stories
        if len(article_summaries) > 1 and rank <= 10:
            combined = ' '.join([s['summary'] for s in article_summaries])
            unified = summarizer.abstractive(combined)
        else:
            unified = article_summaries[0]['summary']
        
        results.append({
            'global_rank': rank,
            'category': item['category'],
            'category_rank': item['category_rank'],
            'score': cluster['score'],
            'title': cluster['articles'][0].get('title', ''),
            'article_count': len(cluster['articles']),
            'unified_summary': unified,
            'article_summaries': article_summaries
        })
    
    # Save output
    today = datetime.now().strftime('%Y%m%d')
    output_path = f"data/{today}_summaries.json"
    
    output = {
        'metadata': {
            'phase': 'summaries',
            'timestamp': datetime.now().isoformat(),
            'total_stories': len(results),
            'methods_used': dict(methods)
        },
        'stories': results
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    
    # Show top stories
    print("\n" + "="*60)
    print("TOP 3 STORIES")
    print("="*60)
    
    for r in results[:3]:
        print(f"\n{r['global_rank']}. [{r['category'].upper()}] Score: {r['score']}")
        print(f"   {r['title'][:60]}...")
        print(f"   Sources: {r['article_count']}")
        print(f"   Summary: {r['unified_summary'][:100]}...")
    
    print("\n" + "="*60)
    print("PHASE 4 COMPLETE")
    print("="*60)
    print(f"\n  Stories: {len(results)}")
    print(f"🔧 Methods: {dict(methods)}")
    print(f"  Saved: {output_path}")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()