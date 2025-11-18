from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Callable, Any
import time
from datetime import datetime  
import json
import os
from pathlib import Path

# Import normalization functions
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
try:
    from normalizer import ArticleNormalizer, normalize_all_sources, get_all_articles_flat
except ImportError:
    print("Warning: normalizer module not found. Data will not be normalized.")
    ArticleNormalizer = None


class ConcurrentAPIFetcher:
    def __init__(self, max_workers=4, base_dir='data', normalize=True):
        self.max_workers = max_workers
        self.results = {}
        self.base_dir = base_dir
        self.normalize = normalize
        
        # Create directory structure
        # self.raw_dir = os.path.join(base_dir, 'raw')
        # self.normalized_dir = os.path.join(base_dir, 'normalized')
        # self.combined_dir = os.path.join(base_dir, 'combined')
        
        # Path(self.raw_dir).mkdir(parents=True, exist_ok=True)
        # Path(self.normalized_dir).mkdir(parents=True, exist_ok=True)
        # Path(self.combined_dir).mkdir(parents=True, exist_ok=True)
    
    def add_task(self, name: str, func: Callable, *args, **kwargs) -> Dict[str, Callable]:
        return {
            'name': name,
            'func': func,
            'args': args,
            'kwargs': kwargs
        }
    
    def save_to_json(self, source_name: str, data: Any, metadata: Dict = None):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{source_name.lower()}_{timestamp}.json"
        
        # Save raw data first
        raw_filepath = os.path.join(self.raw_dir, filename)
        raw_output = {
            "metadata": {
                "source": source_name,
                "fetch_timestamp": datetime.now().isoformat(),
                "article_count": len(data) if isinstance(data, list) else 1,
                "normalized": False,
                **(metadata or {})
            },
            "articles": data
        }
        
        try:
            with open(raw_filepath, 'w', encoding='utf-8') as f:
                json.dump(raw_output, f, indent=2, ensure_ascii=False, default=str)
            print(f"   [SAVED RAW] {filename} → data/raw/")
        except Exception as e:
            print(f"   [ERROR] Failed to save raw {filename}: {str(e)}")
            return None

        # Save normalized data if enabled
        if self.normalize and ArticleNormalizer:
            try:
                normalized_data = ArticleNormalizer.normalize_batch(source_name, data)
                normalized_filepath = os.path.join(self.normalized_dir, filename)
                
                normalized_output = {
                    "metadata": {
                        "source": source_name,
                        "fetch_timestamp": datetime.now().isoformat(),
                        "article_count": len(normalized_data),
                        "normalized": True,
                        **(metadata or {})
                    },
                    "articles": normalized_data
                }
                
                with open(normalized_filepath, 'w', encoding='utf-8') as f:
                    json.dump(normalized_output, f, indent=2, ensure_ascii=False, default=str)
                print(f"   [SAVED NORMALIZED] {filename} → data/normalized/")
                
                return normalized_filepath
                
            except Exception as e:
                print(f"   [WARNING] Failed to normalize {source_name}: {str(e)}")
                return raw_filepath
        
        return raw_filepath

    
    def fetch_all(self, tasks: List[Dict], save_json=True) -> Dict[str, Any]:
        results = {}
        start_time = time.time()
        
        print(f"\n{'='*80}")
        print(f"Starting concurrent fetch of {len(tasks)} API sources...")
        print(f"   Using {self.max_workers} worker threads")
        print(f"   Normalization: {'ENABLED' if self.normalize else 'DISABLED'}")
        print(f"{'='*80}\n")
        if save_json:
            print(f"Data structure:")
            print(f"   {os.path.abspath(self.raw_dir)}/")
            print(f"   {os.path.abspath(self.normalized_dir)}/")
            print(f"   {os.path.abspath(self.combined_dir)}/")
        print(f"{'='*80}\n")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks to the thread pool
            future_to_task = {
                executor.submit(task['func'], *task['args'], **task['kwargs']): task['name']
                for task in tasks
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_task):
                task_name = future_to_task[future]
                try:
                    result = future.result()
                    
                    # Store result
                    results[task_name] = {
                        'status': 'success',
                        'data': result,
                        'error': None,
                        'fetched_at': datetime.now().isoformat()
                    }
                    
                    item_count = len(result) if result else 0
                    print(f"[SUCCESS] {task_name}: Completed ({item_count} items)")
                    
                    # Save to JSON if enabled
                    if save_json and result:
                        json_path = self.save_to_json(task_name, result)
                        results[task_name]['json_file'] = json_path
                except Exception as e:
                    results[task_name] = {
                        'status': 'error',
                        'data': None,
                        'error': str(e),
                        'fetched_at': datetime.now().isoformat()
                    }
                    print(f"[ERROR] {task_name}: {str(e)}")

        elapsed = time.time() - start_time
        print(f"\n{'='*80}")
        print(f"✨ All API calls completed in {elapsed:.2f} seconds")
        print(f"{'='*80}\n")
        
        self.results = results
        return results
    
    def get_result(self, name: str) -> Any:
        if name in self.results and self.results[name]['status'] == 'success':
            return self.results[name]['data']
        return None
    
    def get_all_successful_results(self) -> Dict[str, Any]:
        return {
            name: result['data'] 
            for name, result in self.results.items() 
            if result['status'] == 'success'
        }
    
    def get_normalized_results(self) -> Dict[str, List[Dict]]:
        """
        Get normalized results from all successful fetches.
        Only works if normalization is enabled.
        """
        if not self.normalize or not ArticleNormalizer:
            print("Warning: Normalization is not enabled")
            return self.get_all_successful_results()
        
        normalized = normalize_all_sources(self.results)
        return normalized
    
    def get_all_articles_combined(self) -> List[Dict]:
        """
        Get all articles from all sources combined into a single flat list.
        Articles will be normalized if normalization is enabled.
        """
        if self.normalize and ArticleNormalizer:
            normalized = self.get_normalized_results()
            return get_all_articles_flat(normalized)
        else:
            # Return raw combined data
            all_articles = []
            for result in self.results.values():
                if result['status'] == 'success' and result['data']:
                    all_articles.extend(result['data'])
            return all_articles
    
    def print_summary(self):
        """Print a summary of all fetch operations."""
        if not self.results:
            print("No results to summarize.")
            return
        
        successful = sum(1 for r in self.results.values() if r['status'] == 'success')
        failed = len(self.results) - successful
        
        print(f"\n{'='*80}")
        print(f"FETCH SUMMARY")
        print(f"{'='*80}")
        print(f"Successful: {successful}")
        print(f"Failed: {failed}")
        print(f"Success Rate: {(successful/len(self.results)*100):.1f}%")
        print(f"Normalization: {'ENABLED' if self.normalize else 'DISABLED'}")
        
        if successful > 0:
            print(f"\nFiles saved in:")
            print(f"  📁 data/raw/ - Original API responses")
            if self.normalize:
                print(f"  📁 data/normalized/ - Normalized individual files")
            print(f"  📁 data/combined/ - Combined files (all sources)")
        
        print(f"{'='*80}\n")
    
    def save_combined_json(self, filename="combined_all_sources.json"):
        """
        Save all successful results into a single combined JSON file.
        Saves normalized version to combined directory.
        
        Args:
            filename (str): Name for the combined file
            
        Returns:
            Path to the combined file or None if failed
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(self.combined_dir, f"{timestamp}_{filename}")
        
        # Prepare normalized data
        if self.normalize and ArticleNormalizer:
            # Save normalized combined data
            normalized_results = self.get_normalized_results()
            all_articles = get_all_articles_flat(normalized_results)
            
            combined_data = {
                "metadata": {
                    "fetch_timestamp": datetime.now().isoformat(),
                    "sources_count": len(normalized_results),
                    "total_articles": len(all_articles),
                    "normalized": True,
                    "schema_version": "1.0"
                },
                "articles": all_articles,
                "sources_breakdown": {
                    source: len(articles) 
                    for source, articles in normalized_results.items()
                }
            }
        else:
            # Save raw combined data (shouldn't happen with normalize=True, but just in case)
            combined_data = {
                "metadata": {
                    "fetch_timestamp": datetime.now().isoformat(),
                    "sources_count": len([r for r in self.results.values() if r['status'] == 'success']),
                    "total_articles": sum(
                        len(r['data']) if r['status'] == 'success' and r['data'] else 0 
                        for r in self.results.values()
                    ),
                    "normalized": False
                },
                "sources": {}
            }
            
            for name, result in self.results.items():
                if result['status'] == 'success':
                    combined_data['sources'][name] = {
                        "fetched_at": result['fetched_at'],
                        "article_count": len(result['data']) if result['data'] else 0,
                        "articles": result['data']
                    }
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(combined_data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"\n[SAVED COMBINED] {filename} → data/combined/")
            print(f"                 Total articles: {combined_data['metadata']['total_articles']}")
            return filepath
            
        except Exception as e:
            print(f"\n[ERROR] Failed to save combined file: {str(e)}")
            return None