import os
import requests
from dotenv import load_dotenv
import config.settings

load_dotenv()

hf_api = config.settings.HF_TOKEN

# You can easily swap the model here:
# facebook/bart-large-cnn  →   good for general summaries
# microsoft/Phi-3-mini-4k-instruct  →  lightweight
# meta-llama/Llama-3.2-3B-Instruct  →  large context, solid summaries
MODEL_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-cnn"

headers = {"Authorization": f"Bearer {hf_api}"}

def summarize(text: str):
    if not text:
        return None
    payload = {"inputs": text}
    try:
        response = requests.post(MODEL_URL, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and "summary_text" in data[0]:
            return data[0]["summary_text"]
        return data
    except requests.exceptions.RequestException as e:
        print(f"Summarization error: {e}")
        return None
