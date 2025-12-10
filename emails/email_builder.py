"""
Email Builder - Builds clean HTML email from story data
Located in emails/ folder
"""

import json
from datetime import datetime
from typing import List, Dict, Any


class EmailBuilder:
    
    CATEGORIES = {
        'technology': 'TECHNOLOGY',
        'health': 'HEALTH',
        'sports': 'SPORTS',
        'business': 'BUSINESS',
        'internal_affairs': 'INTERNAL AFFAIRS',
        'world_news': 'WORLD NEWS',
        'breaking_news': 'BREAKING NEWS'
    }
    
    def __init__(self):
        pass
    
    def build_html(self, top_10_stories, category_stories, date_str):
        """
        Build complete HTML email.
        
        Args:
            top_10_stories: List of dicts with story data
            category_stories: Dict of {category: [stories]}
            date_str: Date string (YYYYMMDD)
        
        Returns:
            str: HTML content
        """
        # Parse date for display
        date_obj = datetime.strptime(date_str, '%Y%m%d')
        date_display = date_obj.strftime('%B %d, %Y')
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 700px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            border-bottom: 2px solid #333;
            padding-bottom: 15px;
            margin-bottom: 25px;
        }}
        .header h1 {{
            margin: 0;
            font-size: 24px;
            font-weight: 600;
        }}
        .header p {{
            margin: 5px 0 0 0;
            color: #666;
            font-size: 14px;
        }}
        .section {{
            margin-bottom: 30px;
        }}
        .section-title {{
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 15px;
            border-bottom: 1px solid #ddd;
            padding-bottom: 8px;
        }}
        .story {{
            margin-bottom: 20px;
            padding-bottom: 20px;
            border-bottom: 1px solid #eee;
        }}
        .story:last-child {{
            border-bottom: none;
        }}
        .story-title {{
            font-size: 15px;
            font-weight: 600;
            margin: 0 0 8px 0;
            line-height: 1.4;
        }}
        .story-meta {{
            font-size: 13px;
            color: #666;
            margin-bottom: 10px;
        }}
        .story-rank {{
            font-weight: 600;
            color: #333;
        }}
        .story-category {{
            display: inline-block;
            background-color: #f0f0f0;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 12px;
            font-weight: 500;
        }}
        .story-summary {{
            font-size: 14px;
            color: #444;
            margin: 10px 0;
            line-height: 1.5;
        }}
        .delta-section {{
            background-color: #f9f9f9;
            padding: 12px;
            border-left: 3px solid #ddd;
            margin: 10px 0;
            font-size: 13px;
        }}
        .delta-title {{
            font-weight: 600;
            margin-bottom: 8px;
            color: #333;
        }}
        .delta-angle {{
            margin: 5px 0;
            padding-left: 15px;
        }}
        .sources {{
            font-size: 12px;
            color: #666;
            margin-top: 8px;
        }}
        .sources-label {{
            font-weight: 500;
        }}
        .divider {{
            border-bottom: 1px solid #ddd;
            margin: 20px 0;
        }}
        .footer {{
            text-align: center;
            color: #999;
            font-size: 12px;
            margin-top: 30px;
            padding-top: 15px;
            border-top: 1px solid #eee;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Daily News Digest</h1>
        <p>{date_display}</p>
    </div>
"""
        
        # Top 10 section
        html += self._build_top_10(top_10_stories)
        
        # By category sections
        for category in self.CATEGORIES.keys():
            if category in category_stories and category_stories[category]:
                html += self._build_category_section(
                    category,
                    category_stories[category]
                )
        
        # Footer
        html += """
    <div class="footer">
        <p>This is an automated daily digest. Generated at 9:00 AM.</p>
    </div>
</body>
</html>
"""
        
        return html
    
    def _build_top_10(self, stories):
        """Build the top 10 section."""
        html = '<div class="section">\n'
        html += '<div class="section-title">Today\'s Top 10</div>\n'
        
        for idx, story in enumerate(stories[:10], 1):
            html += self._build_story_summary(idx, story)
        
        html += '</div>\n<div class="divider"></div>\n'
        return html
    
    def _build_category_section(self, category, stories):
        """Build a category section."""
        html = '<div class="section">\n'
        category_name = self.CATEGORIES.get(category, category.upper())
        html += f'<div class="section-title">{category_name} ({len(stories)} Stories)</div>\n'
        
        for idx, story in enumerate(stories, 1):
            html += self._build_story_full(idx, story, category)
        
        html += '</div>\n<div class="divider"></div>\n'
        return html
    
    def _build_story_summary(self, rank, story):
        """Build a story in top 10 format (summary only)."""
        title = story.get('title', 'Untitled')
        category = story.get('category', 'unknown').upper()
        score = story.get('score', 0)
        article_count = story.get('article_count', 0)
        summary = story.get('unified_summary', '')
        
        # Truncate summary to first sentence
        summary_short = summary.split('.')[0] + '.' if summary else ''
        
        html = '<div class="story">\n'
        html += f'<div class="story-title"><span class="story-rank">#{rank}.</span> {title}</div>\n'
        html += f'<div class="story-meta">'
        html += f'<span class="story-category">{category}</span> '
        html += f'Score: {score:.1f} | Sources: {article_count}'
        html += '</div>\n'
        html += f'<div class="story-summary">{summary_short}</div>\n'
        html += '</div>\n'
        
        return html
    
    def _build_story_full(self, rank, story, category):
        """Build a story in full format (with delta analysis)."""
        title = story.get('title', 'Untitled')
        score = story.get('score', 0)
        article_count = story.get('article_count', 0)
        summary = story.get('unified_summary', '')
        article_summaries = story.get('article_summaries', {})
        delta_analysis = story.get('delta_analysis', {})
        
        # Parse JSON strings if needed
        if isinstance(article_summaries, str):
            article_summaries = json.loads(article_summaries)
        if isinstance(delta_analysis, str):
            delta_analysis = json.loads(delta_analysis)
        
        html = '<div class="story">\n'
        html += f'<div class="story-title">#{rank}. {title}</div>\n'
        html += f'<div class="story-meta">Score: {score:.1f} | Sources: {article_count}</div>\n'
        html += f'<div class="story-summary">{summary}</div>\n'
        
        # Delta analysis
        # if delta_analysis:
        #     perspectives = delta_analysis.get('perspectives', [])
        #     if perspectives:
        #         html += '<div class="delta-section">\n'
        #         html += '<div class="delta-title">Different Angles</div>\n'
        #         for perspective in perspectives[:3]:  # Show top 3 angles
        #             if isinstance(perspective, dict):
        #                 source = perspective.get('source', 'Source')
        #                 angle = perspective.get('angle', '')
        #                 html += f'<div class="delta-angle"><strong>{source}:</strong> {angle}</div>\n'
        #             else:
        #                 html += f'<div class="delta-angle">{perspective}</div>\n'
        #         html += '</div>\n'
        
        # # Sources
        # if article_summaries:
        #     sources = [item.get('source_name', 'Unknown') for item in article_summaries.values() 
        #               if isinstance(article_summaries, dict)]
        #     if sources:
        #         html += f'<div class="sources"><span class="sources-label">Sources:</span> {", ".join(sources)}</div>\n'
        
        # html += '</div>\n'
        
        return html