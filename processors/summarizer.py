import requests
import logging
from typing import Optional, List
from config.settings import HF_API_URL, HF_TOKEN, SUMMARIZATION_MAX_LENGTH, SUMMARIZATION_MIN_LENGTH

logger = logging.getLogger(__name__)

class Summarizer:
    """Handles text summarization using HuggingFace models."""
    
    def __init__(self, api_token: str = None):
        self.api_token = api_token or HF_TOKEN
        self.api_url = HF_API_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
        }
        
    def summarize(self, text: str, max_length: int = None, min_length: int = None) -> Optional[str]:
        """Summarize text using HuggingFace API.
        
        Args:
            text: Text to summarize
            max_length: Maximum length of summary
            min_length: Minimum length of summary
            
        Returns:
            Summary text or None if failed
        """
        if not text or len(text) < 100:
            return text  # Too short to summarize
            
        max_length = max_length or SUMMARIZATION_MAX_LENGTH
        min_length = min_length or SUMMARIZATION_MIN_LENGTH
        
        try:
            # Truncate input if too long (BART has token limits)
            if len(text) > 1024:
                text = text[:1024] + "..."
                
            payload = {
                "inputs": text,
                "parameters": {
                    "max_length": max_length,
                    "min_length": min_length,
                    "do_sample": False
                }
            }
            
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            
            # Handle different response formats
            if isinstance(result, list) and len(result) > 0:
                summary = result[0].get("summary_text", "")
            elif isinstance(result, dict):
                summary = result.get("summary_text", "")
            else:
                summary = str(result)
                
            return summary.strip() if summary else None
            
        except requests.RequestException as e:
            logger.error(f"Error calling HuggingFace API: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error in summarization: {e}")
            return None
    
    def summarize_batch(self, texts: List[str]) -> List[Optional[str]]:
        """Summarize multiple texts.
        
        Args:
            texts: List of texts to summarize
            
        Returns:
            List of summaries (None for failed summaries)
        """
        summaries = []
        for text in texts:
            summary = self.summarize(text)
            summaries.append(summary)
            
        return summaries
    
    def create_bullet_summary(self, text: str, max_bullets: int = 3) -> Optional[str]:
        """Create a bullet-point summary.
        
        Args:
            text: Text to summarize
            max_bullets: Maximum number of bullet points
            
        Returns:
            Bullet-point summary or None if failed
        """
        summary = self.summarize(text, max_length=150 * max_bullets)
        
        if not summary:
            return None
            
        # Split into sentences and create bullets
        sentences = summary.split('. ')
        bullets = []
        
        for i, sentence in enumerate(sentences[:max_bullets]):
            if sentence.strip():
                bullets.append(f"• {sentence.strip()}")
                
        return '\n'.join(bullets) if bullets else None