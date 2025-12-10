"""
Phase 4.b: Export to SQLite database for long-term storage.
FIXED: Appends to existing database instead of recreating it.

Input: data/YYYYMMDD_summaries.json
Output: data/news.db (appends, doesn't overwrite)
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta

from core import load_json, get_latest_file, today, print_header, print_footer


class Database:
    
    def __init__(self, db_path="data/news.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
    
    def _create_tables(self):
        """Create tables if they don't exist (won't overwrite existing)."""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                global_rank INTEGER,
                category TEXT,
                category_rank INTEGER,
                score REAL,
                title TEXT,
                article_count INTEGER,
                unified_summary TEXT,
                article_summaries TEXT,
                delta_analysis TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_date ON stories(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON stories(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_date_title ON stories(date, title)")
        
        self.conn.commit()
    
    def story_exists(self, date, title):
        """Check if this story already exists for this date (prevent duplicates)."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id FROM stories WHERE date = ? AND title = ?",
            (date, title)
        )
        return cursor.fetchone() is not None
    
    def insert_story(self, date, story):
        """Insert a story into the database."""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO stories 
            (date, global_rank, category, category_rank, score, title, 
             article_count, unified_summary, article_summaries, delta_analysis)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            date,
            story['global_rank'],
            story['category'],
            story['category_rank'],
            story['score'],
            story['title'],
            story['article_count'],
            story['unified_summary'],
            json.dumps(story['article_summaries']),
            json.dumps(story.get('delta_analysis', {}))
        ))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def get_stories_by_date(self, date):
        """Get all stories for a specific date."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM stories WHERE date = ? ORDER BY global_rank", (date,))
        return [dict(row) for row in cursor.fetchall()]
    
    def cleanup(self, days=7):
        """Delete stories older than N days to keep database size manageable."""
        cursor = self.conn.cursor()
        cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')
        
        cursor.execute("DELETE FROM stories WHERE date < ?", (cutoff,))
        deleted = cursor.rowcount
        
        self.conn.commit()
        cursor.execute("VACUUM")
        
        return deleted
    
    def stats(self):
        """Get database statistics."""
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM stories")
        total = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(DISTINCT date) FROM stories")
        days = cursor.fetchone()[0]
        
        size = os.path.getsize(self.db_path) / 1024 if os.path.exists(self.db_path) else 0
        
        return {
            'total_stories': total,
            'days': days,
            'size_kb': round(size, 2)
        }
    
    def close(self):
        self.conn.close()


def load_summaries():
    """Load latest summaries from JSON."""
    filepath = get_latest_file("data", "_summaries.json")
    if not filepath:
        print("No summaries.json found. Run summarize.py first.")
        return None, None
    
    print(f"Loading: {filepath}")
    data = load_json(filepath)
    return data, filepath


def main():
    print_header("PHASE 5: EXPORTING TO DATABASE")
    
    # Load data
    data, filepath = load_summaries()
    if not data:
        return
    
    stories = data.get('stories', [])
    print(f"Loaded {len(stories)} stories\n")
    
    # Initialize database (uses existing if it exists)
    db = Database()
    
    # Cleanup old data (keep last 7 days)
    deleted = db.cleanup(days=7)
    if deleted:
        print(f"Cleaned up {deleted} old stories")
    
    # Check which stories already exist for today
    existing_count = 0
    new_count = 0
    skipped = []
    
    print(f"\nProcessing stories for {today()}...")
    for story in stories:
        if db.story_exists(today(), story['title']):
            existing_count += 1
            skipped.append(story['title'][:40])
        else:
            db.insert_story(today(), story)
            new_count += 1
    
    # Stats
    stats = db.stats()
    
    print_header("PHASE 5 COMPLETE")
    print(f"New stories added: {new_count}")
    if existing_count > 0:
        print(f"Skipped (already existed): {existing_count}")
    print(f"Database: {db.db_path}")
    print(f"Total stories in DB: {stats['total_stories']}")
    print(f"Days of data: {stats['days']}")
    print(f"Size: {stats['size_kb']} KB")
    print_footer()
    
    if skipped and len(skipped) <= 5:
        print(f"\nSkipped stories:")
        for s in skipped:
            print(f"  - {s}")
    
    db.close()


if __name__ == "__main__":
    main()