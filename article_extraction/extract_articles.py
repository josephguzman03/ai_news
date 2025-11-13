"""
Article extraction script - modifies combined JSON directly with full article text.
"""

import json
import os
import glob
from article_extractor.article_extractor import ArticleExtractor


def open_json_by_date(date_str):
    """    
    Args:
        date_str (str): Date in 'YYYYMMDD' format (e.g., '20251113').

    Returns:
        tuple: (data_dict, filepath) or (None, None) if not found
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    raw_dir = os.path.join(base_dir, "data", "combined")
    pattern = os.path.join(raw_dir, f"{date_str}_*_combined_all_sources.json")
    matches = glob.glob(pattern)

    if not matches:
        print(f"No file found for date {date_str} in {raw_dir}")
        return None, None

    # If multiple files exist for that date, pick the most recent one
    latest_file = max(matches, key=os.path.getmtime)

    try:
        with open(latest_file, "r", encoding='utf-8') as f:
            data = json.load(f)
        print(f"✅ Loaded file: {os.path.basename(latest_file)}")
        return data, latest_file
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return None, None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None, None


def save_json(data, filepath):
    """Save the modified JSON back to file."""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Saved updated JSON to: {os.path.basename(filepath)}")
        return True
    except Exception as e:
        print(f"\n❌ Error saving JSON: {e}")
        return False


def extract_articles_for_date(date_str, limit=None, start_from=0):
    """
    Extract full text for all articles and add to combined JSON.
    
    Args:
        date_str: Date in YYYYMMDD format
        limit: Optional limit on number of articles to process
        start_from: Skip first N articles (useful for resuming)
    """
    # Load normalized data and get filepath
    data, filepath = open_json_by_date(date_str)
    if not data or not filepath:
        return
    
    articles = data.get('articles', [])
    total = len(articles)
    
    print(f"\n{'='*80}")
    print(f"ARTICLE EXTRACTION - {date_str}")
    print(f"{'='*80}")
    print(f"Total articles: {total}")
    print(f"Mode: Modifying combined JSON directly")
    
    if limit:
        print(f"Processing limit: {limit}")
    if start_from > 0:
        print(f"Starting from article #{start_from + 1}")
    
    print(f"{'='*80}\n")
    
    # Initialize extractor (no need for output_dir since we're modifying JSON)
    extractor = ArticleExtractor(rate_limit=2.0)
    
    # Determine which articles to process
    end_index = start_from + limit if limit else total
    
    # Process each article
    for i in range(start_from, min(end_index, total)):
        article = articles[i]
        
        print(f"\n[{i+1}/{total}]", end='')
        
        # Extract article text
        result = extractor.extract_article(article)
        
        # Add extraction results directly to the article in the JSON
        article['full_text'] = result['full_text']
        article['word_count'] = result['word_count']
        article['extraction_method'] = result['extraction_method']
        article['extraction_status'] = result['extraction_status']
        article['extraction_timestamp'] = result['extraction_timestamp']
        
        if result.get('error_message'):
            article['extraction_error'] = result['error_message']
    
    # Update metadata to indicate extraction was done
    if 'metadata' not in data:
        data['metadata'] = {}
    
    data['metadata']['extraction_completed'] = True
    data['metadata']['extraction_timestamp'] = result['extraction_timestamp']
    data['metadata']['articles_processed'] = min(end_index, total) - start_from
    
    # Print final stats
    extractor.print_stats()
    
    # Save the modified JSON
    if save_json(data, filepath):
        print(f"\n✅ Combined JSON updated with full article text!")
        print(f"📁 File: {filepath}")
    else:
        print(f"\n❌ Failed to save updated JSON")


def preview_articles(date_str, num=5):
    """Preview articles without extraction."""
    data, _ = open_json_by_date(date_str)
    if not data:
        return
    
    articles = data.get('articles', [])
    
    print(f"\n{'='*80}")
    print(f"PREVIEW - First {num} Articles")
    print(f"{'='*80}\n")
    
    for i, article in enumerate(articles[:num], 1):
        print(f"{i}. [{article['source_api']}] {article['title']}")
        print(f"   URL: {article['url']}")
        print(f"   Author: {article.get('author', 'Unknown')}")
        
        # Check if already has full_text
        if article.get('full_text'):
            word_count = article.get('word_count', 0)
            print(f"   ✅ Already extracted ({word_count} words)")
        else:
            # Check if it has API content
            metadata = article.get('metadata', {})
            if metadata.get('content'):
                content_preview = metadata['content'][:100]
                print(f"   API Content: {content_preview}...")
        
        print()


def test_single_article(date_str, index=0):
    """Test extraction on a single article and update JSON."""
    data, filepath = open_json_by_date(date_str)
    if not data or not filepath:
        return
    
    articles = data.get('articles', [])
    if index >= len(articles):
        print(f"Error: Index {index} out of range (only {len(articles)} articles)")
        return
    
    article = articles[index]
    
    print(f"\n{'='*80}")
    print(f"TESTING SINGLE ARTICLE")
    print(f"{'='*80}")
    print(f"Title: {article['title']}")
    print(f"Source: {article['source_api']}")
    print(f"URL: {article['url']}")
    print(f"{'='*80}\n")
    
    # Extract
    extractor = ArticleExtractor(rate_limit=1.0)
    result = extractor.extract_article(article)
    
    # Print result
    print(f"\n{'='*80}")
    print(f"RESULT")
    print(f"{'='*80}")
    print(f"Status: {result['extraction_status']}")
    print(f"Method: {result['extraction_method']}")
    print(f"Word Count: {result['word_count']}")
    
    if result['full_text']:
        print(f"\n--- First 500 characters ---")
        print(result['full_text'][:500])
        print(f"\n... ({result['word_count']} words total)")
    else:
        print(f"Error: {result.get('error_message')}")
    
    # Add extraction results to the article
    article['full_text'] = result['full_text']
    article['word_count'] = result['word_count']
    article['extraction_method'] = result['extraction_method']
    article['extraction_status'] = result['extraction_status']
    article['extraction_timestamp'] = result['extraction_timestamp']
    
    if result.get('error_message'):
        article['extraction_error'] = result['error_message']
    
    # Save updated JSON
    if save_json(data, filepath):
        print(f"\n✅ Article added to combined JSON!")
    else:
        print(f"\n❌ Failed to update JSON")


def check_extraction_status(date_str):
    """Check how many articles have been extracted."""
    data, _ = open_json_by_date(date_str)
    if not data:
        return
    
    articles = data.get('articles', [])
    total = len(articles)
    
    extracted = sum(1 for a in articles if a.get('full_text'))
    success = sum(1 for a in articles if a.get('extraction_status') == 'success')
    paywall = sum(1 for a in articles if a.get('extraction_status') in ['paywall', 'paywall_site'])
    failed = sum(1 for a in articles if a.get('extraction_status') == 'failed')
    
    print(f"\n{'='*80}")
    print(f"EXTRACTION STATUS - {date_str}")
    print(f"{'='*80}")
    print(f"Total articles:       {total}")
    print(f"✅ Extracted:         {extracted} ({extracted/total*100:.1f}%)")
    print(f"✅ Successful:        {success} ({success/total*100:.1f}%)")
    print(f"🚫 Paywall:           {paywall} ({paywall/total*100:.1f}%)")
    print(f"❌ Failed:            {failed} ({failed/total*100:.1f}%)")
    print(f"⏳ Not attempted:     {total - extracted}")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    # Example usage:
    
    # 1. Preview articles first
    print("="*80)
    print("OPTION 1: Preview articles")
    print("="*80)
    preview_articles("20251113", num=5)
    
    # 2. Check extraction status
    print("\n" + "="*80)
    print("OPTION 2: Check extraction status")
    print("="*80)
    # Uncomment to check:
    # check_extraction_status("20251113")
    
    # 3. Test on a single article first
    print("\n" + "="*80)
    print("OPTION 3: Test single article extraction")
    print("="*80)
    # Uncomment to test:
    # test_single_article("20251113", index=1)
    
    # 4. Extract all articles (or a limited number)
    print("\n" + "="*80)
    print("OPTION 4: Extract articles and update JSON")
    print("="*80)
    print("Uncomment one of the lines below to start extraction:")
    print("# extract_articles_for_date('20251113', limit=10)  # Start with 10 articles")
    print("# extract_articles_for_date('20251113')  # All articles")
    
    # Uncomment to run extraction:
    # extract_articles_for_date("20251113", limit=10)
    extract_articles_for_date("20251113")
    
    # Or resume from a specific article (if interrupted):
    # extract_articles_for_date("20251113", start_from=20, limit=10)