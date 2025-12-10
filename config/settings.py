'''
MIGHT NOT BE ACTIVE
'''

from dotenv import load_dotenv
import os
from typing import Dict, List

load_dotenv()

# API Keys
NEWSAPI_KEY = os.getenv('WORLD_NEWS_API')
MEDIASTACK_KEY = os.getenv('MEDIASTACK')
GUARDIAN_KEY = os.getenv('GUARDIAN_APIKEY')
HF_TOKEN = os.getenv('HF_TOKEN')
REDDIT_ID = os.getenv('REDDIT_CLIENT_ID')
REDDIT_SCT = os.getenv('REDDIT_CLIENT_SECRET')
REDDIT_AGENT =os.getenv('REDDIT_USER_AGENT')

# API Endpoints
NEWSAPI_BASE_URL = "https://newsapi.org/v2/top-headlines"
MEDIASTACK_BASE_URL = "http://api.mediastack.com/v1/news"
HF_API_URL = "https://router.huggingface.co/hf-inference/models/facebook/bart-large-cnn"
GUARDIAN_BASE_URL = "https://content.guardianapis.com/search"

# Categories mapping
CATEGORIES: Dict[str, Dict[str, str]] = {
    "world": {"newsapi": "general", "mediastack": "general"},
    "business": {"newsapi": "business", "mediastack": "business"},
    "health": {"newsapi": "health", "mediastack": "health"},
    "sports": {"newsapi": "sports", "mediastack": "sports"},
    "tech": {"newsapi": "technology", "mediastack": "technology"},
    "science": {"newsapi": "science", "mediastack": "science"},
    "politics": {"newsapi": "general", "mediastack": "politics"}
}

# Source configuration
TRUSTED_SOURCES: List[str] = [
    "Reuters", "Associated Press", "BBC", "NPR", "The Guardian",
    "Financial Times", "The Economist", "Bloomberg", "Wall Street Journal",
    "New York Times", "Washington Post", "PBS", "ProPublica"
]

# Known paywall sources
PAYWALL_SOURCES: List[str] = [
    "Wall Street Journal", "Financial Times", "The Economist",
    "New York Times", "Washington Post", "The Times", "The Telegraph",
    "Business Insider Premium", "The Atlantic", "Foreign Policy"
]

# Bias mitigation settings
BIAS_BALANCE_SOURCES: Dict[str, List[str]] = {
    "left": ["CNN", "MSNBC", "The Guardian", "Huffington Post", "Vox"],
    "center": ["Reuters", "AP", "BBC", "NPR", "Bloomberg", "ABC News"],
    "right": ["Fox News", "The Wall Street Journal", "The Telegraph", "The Spectator"]
}

# Application settings
DEFAULT_COUNTRY = os.getenv('DEFAULT_COUNTRY', 'us')
MAX_ARTICLES_PER_CATEGORY = int(os.getenv('MAX_ARTICLES_PER_CATEGORY', '5'))
SUMMARIZATION_MAX_LENGTH = 200
SUMMARIZATION_MIN_LENGTH = 50