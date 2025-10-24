from dotenv import load_dotenv
import os
import requests

load_dotenv()
news_api = os.getenv('WORLD_NEWS_API')

categories = {
    "world": "general",
    "business": "business",
    "health": "health",
    "sports": "sports",
    "tech": "technology"
}

base_url = "https://newsapi.org/v2/top-headlines"
country = "us"

all_articles = {}

for cat_name, cat_param in categories.items():
    url = f"{base_url}?country={country}&category={cat_param}&pageSize=5&apiKey={news_api}"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        articles = data.get("articles", [])[:5]
        
        # Clean structure — only the fields we care about
        simplified = []
        for a in articles:
            simplified.append({
                "title": a.get("title"),
                "source": a.get("source", {}).get("name"),
                "url": a.get("url"),
                "publishedAt": a.get("publishedAt"),
                "description": a.get("description"),
                "content": a.get("content")
            })
        
        all_articles[cat_name] = simplified

testing = all_articles['business'][1]['content']
import os
import requests

API_URL = "https://router.huggingface.co/hf-inference/models/facebook/bart-large-cnn"
headers = {
    "Authorization": f"Bearer {os.environ['HF_TOKEN']}",
}

def query(payload):
    response = requests.post(API_URL, headers=headers, json=payload)
    return response.json()

output = query({
    "inputs": testing
    })

print(output)
