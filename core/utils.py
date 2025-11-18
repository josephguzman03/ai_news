import json
import os
from datetime import datetime


def load_json(filepath):
    """Load JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json(data, filepath):
    """Save data to JSON file."""
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else '.', exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"💾 Saved: {filepath}")


def get_latest_file(directory, pattern):
    """Get most recent file matching pattern."""
    if not os.path.exists(directory):
        return None
    
    files = [f for f in os.listdir(directory) if pattern in f]
    if not files:
        return None
    
    return os.path.join(directory, sorted(files)[-1])


def timestamp():
    """Get current timestamp string."""
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def today():
    """Get today's date string."""
    return datetime.now().strftime('%Y%m%d')


def split_sentences(text):
    """Simple sentence splitter."""
    if not text:
        return []
    sentences = text.replace('! ', '!|').replace('? ', '?|').replace('. ', '.|').split('|')
    return [s.strip() for s in sentences if len(s.strip()) > 20]


def print_header(title):
    """Print a formatted header."""
    print("\n" + "="*60)
    print(title)
    print("="*60 + "\n")


def print_footer():
    """Print a formatted footer."""
    print("\n" + "="*60 + "\n")