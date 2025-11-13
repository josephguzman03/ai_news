"""
Article text extraction pipeline with ethical scraping practices.
Tier 0: Check API content
Tier 1: Trafilatura
Tier 2: Playwright (for JS-heavy sites)
Tier 3: Archive fallback
"""

import os
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, Tuple
import trafilatura
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout


class ArticleExtractor:
    """Multi-tier article text extraction with ethical practices."""
    
    # Known paywall sites to skip scraping entirely
    PAYWALL_SITES = [
        'nytimes.com', 'wsj.com', 'ft.com', 'bloomberg.com',
        'economist.com', 'washingtonpost.com', 'newyorker.com',
        'theathletic.com', 'barrons.com'
    ]
    
    # Paywall indicator patterns
    PAYWALL_INDICATORS = [
        'subscribe to continue',
        'subscription required',
        'create account to read',
        'this article is for subscribers',
        'become a member to read',
        'unlock this article',
        'paywall',
        'register to continue'
    ]
    
    def __init__(self, output_dir='data/articles', rate_limit=2.0):
        """
        Initialize the extractor.
        
        Args:
            output_dir: Directory to save extracted articles
            rate_limit: Seconds to wait between requests
        """
        self.output_dir = output_dir
        self.rate_limit = rate_limit
        self.stats = {
            'api': 0,
            'trafilatura': 0,
            'playwright': 0,
            'archive': 0,
            'paywall': 0,
            'failed': 0
        }
        
        # Create directory structure
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        Path(os.path.join(output_dir, 'success')).mkdir(exist_ok=True)
        Path(os.path.join(output_dir, 'failed')).mkdir(exist_ok=True)
        
    def is_paywall_site(self, url):
        """Check if URL is from a known paywall site."""
        url_lower = url.lower()
        return any(site in url_lower for site in self.PAYWALL_SITES)
    
    def detect_paywall_in_text(self, text):
        """Detect paywall indicators in extracted text."""
        if not text or len(text) < 300:  # Suspiciously short
            return True
        
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in self.PAYWALL_INDICATORS)
    
    def check_api_content(self, article):
        """
        Check if article already has full content from API. 
        Full text if available and >200 chars, None otherwise
        """
        # Check metadata for content
        metadata = article.get('metadata', {})
        content = metadata.get('content', '')
        
        # NewsAPI often truncates with "... [+xxx chars]"
        if content and len(content) > 200 and '[+' not in content:
            return content
        
        return None
    
    def extract_with_trafilatura(self, url) :
        """
        Extract article text using Trafilatura.
        """
        try:
            downloaded = trafilatura.fetch_url(url)
            if not downloaded:
                return None, "Failed to download"
            
            # Extract with all features
            text = trafilatura.extract(
                downloaded,
                include_comments=False,
                include_tables=True,
                no_fallback=False
            )
            
            if not text:
                return None, "No content extracted"
            
            # Check for paywall
            if self.detect_paywall_in_text(text):
                return None, "Paywall detected"
            
            return text, "Success"
            
        except Exception as e:
            return None, f"Error: {str(e)}"
    
    def extract_with_playwright(self, url):
        """
        Extract article text using Playwright (JS rendering).
        
        Returns:
            (extracted_text, status_message)
        """
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                
                # Set timeout and navigate
                page.set_default_timeout(15000)  # 15 seconds
                page.goto(url, wait_until='domcontentloaded')
                
                # Wait a bit for JS to load
                page.wait_for_timeout(2000)
                
                # Get page content
                html = page.content()
                browser.close()
                
                # Use trafilatura to parse the rendered HTML
                text = trafilatura.extract(
                    html,
                    include_comments=False,
                    include_tables=True,
                    no_fallback=False
                )
                
                if not text:
                    return None, "No content after JS render"
                
                # Check for paywall
                if self.detect_paywall_in_text(text):
                    return None, "Paywall detected after render"
                
                return text, "Success"
                
        except PlaywrightTimeout:
            return None, "Page timeout"
        except Exception as e:
            return None, f"Error: {str(e)}"
    
    def extract_from_archive(self, url):
        """
        Try to extract from archive.is or web.archive.org.

        """
        # Try archive.is first
        try:
            import requests
            archive_url = f"https://archive.is/newest/{url}"
            response = requests.get(archive_url, timeout=10, allow_redirects=True)
            
            if response.status_code == 200:
                text = trafilatura.extract(response.text)
                if text and len(text) > 300:
                    return text, "Success (archive.is)"
        except:
            pass
        
        # Try web.archive.org
        try:
            import requests
            wayback_url = f"https://web.archive.org/web/{url}"
            response = requests.get(wayback_url, timeout=10)
            
            if response.status_code == 200:
                text = trafilatura.extract(response.text)
                if text and len(text) > 300:
                    return text, "Success (web.archive.org)"
        except:
            pass
        
        return None, "Not found in archives"
    
    def extract_article(self, article):
        """
        Main extraction method - tries all tiers.
        
        Args:
            article: Normalized article dictionary
            
        Returns:
            Dictionary with extraction results
        """
        result = {
            'article_id': article.get('id'),
            'title': article.get('title'),
            'url': article.get('url'),
            'source_api': article.get('source_api'),
            'full_text': None,
            'word_count': 0,
            'extraction_method': None,
            'extraction_status': 'failed',
            'extraction_timestamp': datetime.now().isoformat(),
            'error_message': None
        }
        
        url = article.get('url', '')
        if not url:
            result['error_message'] = "No URL provided"
            return result
        
        print(f"\n  Extracting: {article.get('title', 'Untitled')[:60]}...")
        print(f"   URL: {url}")
        
        # Tier 0: Check API content
        print("   [Tier 0] Checking API content...")
        api_content = self.check_api_content(article)
        if api_content:
            result['full_text'] = api_content
            result['word_count'] = len(api_content.split())
            result['extraction_method'] = 'api'
            result['extraction_status'] = 'success'
            self.stats['api'] += 1
            print("   ✅ Found in API content")
            return result
        
        # Check if it's a known paywall site
        if self.is_paywall_site(url):
            result['extraction_status'] = 'paywall_site'
            result['error_message'] = 'Known paywall site - skipped'
            self.stats['paywall'] += 1
            print("   Known paywall site - skipped")
            return result
        
        # Rate limiting
        time.sleep(self.rate_limit)
        
        # Tier 1: Trafilatura
        print("   [Tier 1] Trying Trafilatura...")
        text, status = self.extract_with_trafilatura(url)
        if text:
            result['full_text'] = text
            result['word_count'] = len(text.split())
            result['extraction_method'] = 'trafilatura'
            result['extraction_status'] = 'success'
            self.stats['trafilatura'] += 1
            print(f"   Success! ({result['word_count']} words)")
            return result
        elif 'paywall' in status.lower():
            result['extraction_status'] = 'paywall'
            result['error_message'] = status
            self.stats['paywall'] += 1
            print(f"   X {status}")
            return result
        
        print(f"  Failed: {status}")
        
        # Tier 2: Playwright (JS rendering)
        print("   [Tier 2] Trying Playwright (JS render)...")
        text, status = self.extract_with_playwright(url)
        if text:
            result['full_text'] = text
            result['word_count'] = len(text.split())
            result['extraction_method'] = 'playwright'
            result['extraction_status'] = 'success'
            self.stats['playwright'] += 1
            print(f"   Success! ({result['word_count']} words)")
            return result
        elif 'paywall' in status.lower():
            result['extraction_status'] = 'paywall'
            result['error_message'] = status
            self.stats['paywall'] += 1
            print(f"   X {status}")
            return result
        
        print(f"   Failed: {status}")
        
        # Tier 3: Archive fallback
        print("   [Tier 3] Trying archive fallback...")
        text, status = self.extract_from_archive(url)
        if text:
            result['full_text'] = text
            result['word_count'] = len(text.split())
            result['extraction_method'] = 'archive'
            result['extraction_status'] = 'success'
            self.stats['archive'] += 1
            print(f"     Success! ({result['word_count']} words)")
            return result
        
        print(f"     Failed: {status}")
        
        # All methods failed
        result['extraction_status'] = 'failed'
        result['error_message'] = 'All extraction methods failed'
        self.stats['failed'] += 1
        print("     All methods failed")
        
        return result
    
    def save_article(self, result, date_str):
        if not date_str:
            date_str = datetime.now().strftime("%Y%m%d")
        
        # Determine subdirectory
        if result['extraction_status'] == 'success':
            subdir = 'success'
        else:
            subdir = 'failed'
        
        # Create date subdirectory
        date_dir = os.path.join(self.output_dir, subdir, date_str)
        Path(date_dir).mkdir(parents=True, exist_ok=True)
        
        # Save text file if we have content
        if result['full_text']:
            filename = f"{result['article_id']}.txt"
            filepath = os.path.join(date_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"Title: {result['title']}\n")
                f.write(f"URL: {result['url']}\n")
                f.write(f"Source: {result['source_api']}\n")
                f.write(f"Extraction Method: {result['extraction_method']}\n")
                f.write(f"Word Count: {result['word_count']}\n")
                f.write(f"Timestamp: {result['extraction_timestamp']}\n")
                f.write("\n" + "="*80 + "\n\n")
                f.write(result['full_text'])
        
        # Save metadata
        metadata_file = os.path.join(self.output_dir, subdir, date_str, 'metadata.json')
        
        # Load existing metadata if it exists
        if os.path.exists(metadata_file):
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
        else:
            metadata = {}
        
        # Add this article's metadata
        metadata[result['article_id']] = {
            'title': result['title'],
            'url': result['url'],
            'source_api': result['source_api'],
            'extraction_method': result['extraction_method'],
            'extraction_status': result['extraction_status'],
            'word_count': result['word_count'],
            'timestamp': result['extraction_timestamp'],
            'error_message': result.get('error_message')
        }
        
        # Save updated metadata
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
    
    def print_stats(self):
        total = sum(self.stats.values())
        if total == 0:
            print("\nNo articles processed yet.")
            return
        
        print("\n" + "="*80)
        print("EXTRACTION STATISTICS")
        print("="*80)
        print(f"  Success (API):         {self.stats['api']:>3} ({self.stats['api']/total*100:>5.1f}%)")
        print(f"  Success (Trafilatura): {self.stats['trafilatura']:>3} ({self.stats['trafilatura']/total*100:>5.1f}%)")
        print(f"  Success (Playwright):  {self.stats['playwright']:>3} ({self.stats['playwright']/total*100:>5.1f}%)")
        print(f"  Success (Archive):     {self.stats['archive']:>3} ({self.stats['archive']/total*100:>5.1f}%)")
        print(f"  Paywall:               {self.stats['paywall']:>3} ({self.stats['paywall']/total*100:>5.1f}%)")
        print(f"  Failed:                {self.stats['failed']:>3} ({self.stats['failed']/total*100:>5.1f}%)")
        print("-"*80)
        success = self.stats['api'] + self.stats['trafilatura'] + self.stats['playwright'] + self.stats['archive']
        print(f"Total Processed:          {total:>3}")
        print(f"Success Rate:             {success/total*100:>5.1f}% (excluding paywalls)")
        print("="*80 + "\n")