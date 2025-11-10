from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Callable, Any
import time
from collector_srcs import news, media, guardian, reddit

from datetime import datetime  
import json
import os
from pathlib import Path

class ConcurrentAPIFetcher:
    def __init__(self, max_workers=4, output_dir='data/raw'):
        self.max_workers = max_workers
        self.results = {}
        self.output_dir = output_dir

        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    def add_task(self, name: str, func: Callable, *args, **kwargs) -> Dict[str, Callable]:
        return {
            'name': name,
            'func': func,
            'args': args,
            'kwargs': kwargs
        }
    
    def save_to_json(self, source_name:str, data: Any, metadata: Dict = None):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{source_name.lower()}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)


        # Prepare output structure
        output = {
            "metadata": {
                "source": source_name,
                "fetch_timestamp": datetime.now().isoformat(),
                "article_count": len(data) if isinstance(data, list) else 1,
                **(metadata or {})
            },
            "articles": data
        }

        # Write to JSON file
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(output, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"   [SAVED] {filename} ({output['metadata']['article_count']} articles)")
            return filepath
            
        except Exception as e:
            print(f"   [ERROR] Failed to save {filename}: {str(e)}")
            return None

    
    def fetch_all(self, tasks: List[Dict], save_json=True) -> Dict[str, Any]:
        results = {}
        start_time = time.time()
        
        print(f"\n{'='*80}")
        print(f"Starting concurrent fetch of {len(tasks)} API sources...")
        print(f"   Using {self.max_workers} worker threads")
        print(f"{'='*80}\n")
        if save_json:
            print(f"Output directory: {os.path.abspath(self.output_dir)}")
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
        
        if successful > 0:
            print(f"\nSaved JSON files:")
            for name, result in self.results.items():
                if result['status'] == 'success' and 'json_file' in result:
                    print(f"  - {name}: {result['json_file']}")
        
        print(f"{'='*80}\n")
    def save_combined_json(self, filename="combined_all_sources.json"):
        """
        Save all successful results into a single combined JSON file.
        
        Args:
            filename (str): Name for the combined file
            
        Returns:
            Path to the combined file or None if failed
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(self.output_dir, f"{timestamp}_{filename}")
        
        combined_data = {
            "metadata": {
                "fetch_timestamp": datetime.now().isoformat(),
                "sources_count": len([r for r in self.results.values() if r['status'] == 'success']),
                "total_articles": sum(
                    len(r['data']) if r['status'] == 'success' and r['data'] else 0 
                    for r in self.results.values()
                )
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
            
            print(f"\n[SAVED] Combined file: {filepath}")
            print(f"        Total articles: {combined_data['metadata']['total_articles']}")
            return filepath
            
        except Exception as e:
            print(f"\n[ERROR] Failed to save combined file: {str(e)}")
            return None
        
def create_concurrent_tasks(news_module, media_module, guardian_module, reddit_module):
    fetcher = ConcurrentAPIFetcher(max_workers=4)
    
    tasks = [
        fetcher.add_task(
            "NewsAPI",
            news.fetch_all_articles,
            "",  # query
            pages=5
        ),
        fetcher.add_task(
            "Mediastack",
            media.fetch_articles,
            limit=5,
            countries="us",
            keywords="technology"
        ),
        fetcher.add_task(
            "Guardian",
            guardian.fetch_guardian_articles,
            query="world",
            page_size=5
        ),
        fetcher.add_task(
            "Reddit_Hot",
            reddit.fetch_reddit_news,
            subreddit="worldnews",
            limit=5,
            sort="hot"
        ),
        fetcher.add_task(
            "Reddit_Top",
            reddit.fetch_reddit_news,
            subreddit="worldnews",
            limit=5,
            sort="top"
        ),
    ]
    
    return fetcher, tasks