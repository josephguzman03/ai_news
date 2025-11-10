import json
import os
from collector_srcs import collector, news, media, guardian, reddit
from config import settings
from collector_srcs.collector import ConcurrentAPIFetcher, create_concurrent_tasks

def main_concurrent():
    from collector_srcs import news, media, guardian, reddit
    
    fetcher, tasks = create_concurrent_tasks(news, media, guardian, reddit)
    
    results = fetcher.fetch_all(tasks, save_json=True)
    
    fetcher.print_summary()
    
    fetcher.save_combined_json()

if __name__ == "__main__":
    main_concurrent()
