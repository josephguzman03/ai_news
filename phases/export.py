"""
Phase 4.b: Export to SQLite database for long-term storage.

Input: data/YYYYMMDD_summaries.json
Output: data/news.db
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
        
        self.conn.commit()
    
    def insert_story(self, date, story):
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
            json.dumps(story['score'])
        ))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def get_stories_by_date(self, date):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM stories WHERE date = ? ORDER BY global_rank", (date,))
        return [dict(row) for row in cursor.fetchall()]
    
    def cleanup(self, days=7):
        cursor = self.conn.cursor()
        cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')
        
        cursor.execute("DELETE FROM stories WHERE date < ?", (cutoff,))
        deleted = cursor.rowcount
        
        self.conn.commit()
        cursor.execute("VACUUM")
        
        return deleted
    
    def stats(self):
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
    """Load latest summaries."""
    filepath = get_latest_file("data", "_summaries.json")
    if not filepath:
        print("❌ No summaries.json found. Run summarize.py first.")
        return None, None
    
    print(f"📂 Loading: {filepath}")
    data = load_json(filepath)
    return data, filepath


def main():
    print_header("PHASE 5: EXPORTING TO DATABASE")
    
    # Load data
    data, filepath = load_summaries()
    if not data:
        return
    
    stories = data.get('stories', [])
    print(f"✅ Loaded {len(stories)} stories\n")
    
    # Initialize database
    db = Database()
    
    # Cleanup old data
    deleted = db.cleanup(days=7)
    if deleted:
        print(f"🧹 Cleaned up {deleted} old stories")
    
    # Check if already exported today
    existing = db.get_stories_by_date(today())
    if existing:
        print(f"⚠️  {len(existing)} stories already exported for {today()}")
        response = input("   Overwrite? (y/n): ").strip().lower()
        if response != 'y':
            print("   Skipped.")
            db.close()
            return
    
    # Export stories
    print(f"\n📤 Exporting to database...")
    for story in stories:
        db.insert_story(today(), story)
    
    # Stats
    stats = db.stats()
    
    print_header("PHASE 5 COMPLETE")
    print(f"📊 Exported: {len(stories)} stories")
    print(f"💾 Database: {db.db_path}")
    print(f"📈 Total stories: {stats['total_stories']}")
    print(f"📅 Days of data: {stats['days']}")
    print(f"📦 Size: {stats['size_kb']} KB")
    print_footer()
    
    db.close()


if __name__ == "__main__":
    main()