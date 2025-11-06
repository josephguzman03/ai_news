from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Callable, Any
import time
from collector_srcs import news, media, guardian, reddit


class ConcurrentAPIFetcher:
    def __init__(self, max_workers=4):
        self.max_workers = max_workers
        self.results = {}
    
    def add_task(self, name: str, func: Callable, *args, **kwargs) -> Dict[str, Callable]:
        return {
            'name': name,
            'func': func,
            'args': args,
            'kwargs': kwargs
        }
    
    def fetch_all(self, tasks: List[Dict]) -> Dict[str, Any]:
        results = {}
        start_time = time.time()
        
        print(f"\n{'='*80}")
        print(f"Starting concurrent fetch of {len(tasks)} API sources...")
        print(f"   Using {self.max_workers} worker threads")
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
                    results[task_name] = {
                        'status': 'success',
                        'data': result,
                        'error': None
                    }
                    print(f"{task_name}: Completed successfully ({len(result) if result else 0} items)")
                    
                except Exception as e:
                    results[task_name] = {
                        'status': 'error',
                        'data': None,
                        'error': str(e)
                    }
                    print(f"{task_name}: Failed - {str(e)}")
        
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
        
        print(f"\nFetch Summary:")
        print(f"   Successful: {successful}")
        print(f"   Failed: {failed}")
        print(f"   Success Rate: {(successful/len(self.results)*100):.1f}%")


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