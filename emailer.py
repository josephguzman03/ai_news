"""
Daily Digest Emailer
Sends curated news digest via email at 9 AM

Usage: python emailer.py
Imports from emails/ folder
FIXED: Queries only today's stories from database
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Any
import os
import sys

# Import from emails folder
from emails.email_tracker import EmailTracker
from emails.email_builder import EmailBuilder
from emails.gmail_sender import GmailSender


class DailyDigestEmailer:
    def __init__(self, db_path="data/news.db", recipient_email=None):
        self.db_path = db_path
        self.recipient_email = recipient_email
        
        # Check if database exists
        if not os.path.exists(db_path):
            print(f"Error: Database not found at {db_path}")
            print("Run the pipeline (collect.py → summarize.py → export.py) first")
            sys.exit(1)
        
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.today = datetime.now().strftime('%Y%m%d')
        self.today_display = datetime.now().strftime('%B %d, %Y')
    
    def run(self, recipient_email=None):
        """
        Run the complete email digest workflow.
        
        Args:
            recipient_email: Email address to send to
        
        Returns:
            bool: True if email sent successfully
        """
        recipient_email = recipient_email or self.recipient_email
        if not recipient_email:
            print("Error: No recipient email provided")
            return False
        
        print(f"\n{'='*60}")
        print("DAILY DIGEST EMAILER")
        print(f"{'='*60}\n")
        
        # Step 1: Load TODAY'S stories from database
        print(f"Step 1: Loading stories from database for {self.today}...")
        all_stories = self._load_stories()
        if not all_stories:
            print(f"  ⚠️  No stories found for today ({self.today})")
            print("  Make sure you ran the full pipeline today")
            return False
        
        print(f"  ✓ Loaded {len(all_stories)} stories for today")
        
        # Step 2: Track which have been sent
        print("\nStep 2: Checking for previously sent stories...")
        tracker = EmailTracker(self.db_path)
        sent_ids = tracker.get_sent_stories_today(self.today)
        print(f"  Already sent: {len(sent_ids)} stories")
        
        # Filter to unsent stories
        unsent_stories = [s for s in all_stories if s['id'] not in sent_ids]
        if not unsent_stories:
            print("  All stories already sent today")
            tracker.close()
            return False
        
        print(f"  New stories to send: {len(unsent_stories)}")
        
        # Step 3: Build Top 10
        print("\nStep 3: Building Top 10...")
        top_10 = self._get_top_10(unsent_stories)
        print(f"  ✓ Top 10 stories selected")
        
        # Step 4: Build by category
        print("\nStep 4: Building category breakdown...")
        category_stories = self._get_stories_by_category(unsent_stories)
        for cat, stories in category_stories.items():
            print(f"  {cat}: {len(stories)} stories")
        
        # Step 5: Build HTML
        print("\nStep 5: Building HTML email...")
        builder = EmailBuilder()
        html_content = builder.build_html(top_10, category_stories, self.today)
        print("  ✓ HTML email built")
        
        # Step 6: Send email
        print("\nStep 6: Sending email...")
        sender = GmailSender()
        subject = f"Daily News Digest - {self.today_display}"
        
        if sender.send(recipient_email, subject, html_content):
            # Step 7: Log success
            print("\nStep 7: Logging in database...")
            story_ids = [s['id'] for s in unsent_stories]
            tracker.log_batch(self.today, story_ids)
            print(f"  Logged {len(story_ids)} stories as sent")
            
            print(f"\n{'='*60}")
            print("✓ EMAIL SENT SUCCESSFULLY")
            print(f"{'='*60}")
            print(f"Recipient: {recipient_email}")
            print(f"Stories sent: {len(unsent_stories)}")
            print(f"Top 10 included: {len(top_10)}")
            print(f"Date: {self.today}")
            print()
            
            tracker.close()
            return True
        else:
            print("  Failed to send email")
            tracker.close()
            return False
    
    def _load_stories(self):
        """Load all stories from TODAY ONLY."""
        cursor = self.conn.cursor()
        
        # Query only today's stories
        cursor.execute("""
            SELECT id, date, global_rank, category, category_rank, score, title,
                   article_count, unified_summary, article_summaries, delta_analysis
            FROM stories
            WHERE date = ?
            ORDER BY global_rank ASC
        """, (self.today,))
        
        stories = [dict(row) for row in cursor.fetchall()]
        
        if stories:
            print(f"  Database has {len(stories)} stories for {self.today}")
        
        return stories
    
    def _get_top_10(self, stories):
        """Get top 10 stories by score."""
        # Sort by score (highest first)
        sorted_stories = sorted(stories, key=lambda x: x['score'], reverse=True)
        return sorted_stories[:10]
    
    def _get_stories_by_category(self, stories):
        """Get top 5 stories per category."""
        categories = {
            'technology': [],
            'health': [],
            'sports': [],
            'business': [],
            'internal_affairs': [],
            'world_news': [],
            'breaking_news': []
        }
        
        # Group by category
        for story in stories:
            category = story['category'].lower()
            if category in categories:
                categories[category].append(story)
        
        # Sort each category by score and take top 5
        for category in categories:
            categories[category] = sorted(
                categories[category],
                key=lambda x: x['score'],
                reverse=True
            )[:5]
        
        # Remove empty categories
        return {cat: stories for cat, stories in categories.items() if stories}
    
    def close(self):
        self.conn.close()


def main():
    """Main entry point."""
    import os
    from dotenv import load_dotenv
    
    # Load from project root .env
    load_dotenv()
    recipient_email = os.getenv('RECIPIENT_EMAIL')
    
    if not recipient_email:
        print("Error: RECIPIENT_EMAIL not set in .env file")
        print("See setup_gmail.md for instructions")
        return
    
    emailer = DailyDigestEmailer()
    emailer.run(recipient_email)
    emailer.close()


if __name__ == "__main__":
    main()