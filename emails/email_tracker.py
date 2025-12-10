"""
Email Tracker - Logs sent emails and prevents duplicates
Located in emails/ folder
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Any


class EmailTracker:
    def __init__(self, db_path="data/news.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_table()
    
    def _create_table(self):
        """Create email_sends table if it doesn't exist."""
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS email_sends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                story_id INTEGER NOT NULL,
                sent_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_date_story ON email_sends(date, story_id)")
        self.conn.commit()
    
    def get_sent_stories_today(self, today_date):
        """Get list of story IDs already sent today."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT story_id FROM email_sends WHERE date = ?",
            (today_date,)
        )
        return [row['story_id'] for row in cursor.fetchall()]
    
    def log_send(self, date, story_id):
        """Log that a story was sent."""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO email_sends (date, story_id) VALUES (?, ?)",
            (date, story_id)
        )
        self.conn.commit()
        return cursor.lastrowid
    
    def log_batch(self, date, story_ids):
        """Log multiple stories at once."""
        cursor = self.conn.cursor()
        for story_id in story_ids:
            cursor.execute(
                "INSERT INTO email_sends (date, story_id) VALUES (?, ?)",
                (date, story_id)
            )
        self.conn.commit()
    
    def get_send_history(self, limit=30):
        """Get recent email send history."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT date, COUNT(*) as stories_sent, MAX(sent_at) as last_sent
            FROM email_sends
            GROUP BY date
            ORDER BY date DESC
            LIMIT ?
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]
    
    def close(self):
        self.conn.close()