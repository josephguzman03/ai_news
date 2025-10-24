import requests
from typing import Tuple
import logging
from config.settings import PAYWALL_SOURCES

logger = logging.getLogger(__name__)

class PaywallDetector:
    """Detects paywalls in news articles."""
    
    # Known paywall indicators in HTML
    PAYWALL_INDICATORS = [
        "subscription-required",
        "paywall",
        "subscriber-only",
        "premium-content",
        "members-only",
        "paid-content",
        "subscribe-to-read",
        "register-to-read",
        "login-required",
        "article-limit",
        "free-articles-remaining",
        "metered-paywall"
    ]
    
    # Meta tags that indicate paywalls
    PAYWALL_META_TAGS = [
        "article:content_tier",
        "content:premium",
        "paywall:enabled"
    ]
    
    def __init__(self):
        self.known_paywall_sources = set(s.lower() for s in PAYWALL_SOURCES)
        
    def detect_paywall(self, url: str, source: str = None) -> Tuple[bool, str]:
        """Detect if an article has a paywall.
        
        Args:
            url: Article URL
            source: Source name
            
        Returns:
            Tuple of (has_paywall, paywall_type)
        """
        # First check if source is known to have paywall
        if source and self._is_known_paywall_source(source):
            return True, "known_paywall"
            
        # Try to fetch and analyze the page
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=5, allow_redirects=True)
            
            # Check response headers for paywall indicators
            if self._check_headers_for_paywall(response.headers):
                return True, "header_detected"
                
            # Check HTML content
            content_lower = response.text.lower()
            
            # Check for paywall indicators in content
            for indicator in self.PAYWALL_INDICATORS:
                if indicator in content_lower:
                    logger.info(f"Paywall detected via indicator: {indicator}")
                    return True, "content_indicator"
                    
            # Check meta tags
            if self._check_meta_tags_for_paywall(response.text):
                return True, "meta_tag"
                
            # Check for registration walls
            if self._check_registration_wall(content_lower):
                return True, "registration_wall"
                
            return False, "none"
            
        except requests.RequestException as e:
            logger.debug(f"Error checking paywall for {url}: {e}")
            # If we can't check, assume based on source
            if source and self._is_known_paywall_source(source):
                return True, "assumed_from_source"
            return False, "check_failed"
            
    def _is_known_paywall_source(self, source: str) -> bool:
        """Check if source is known to have paywalls."""
        source_lower = source.lower()
        return any(paywall_source in source_lower for paywall_source in self.known_paywall_sources)
        
    def _check_headers_for_paywall(self, headers: dict) -> bool:
        """Check response headers for paywall indicators."""
        paywall_header_indicators = [
            "x-paywall",
            "x-subscription-required",
            "x-premium-content"
        ]
        
        for header_name in paywall_header_indicators:
            if header_name in headers:
                return True
                
        return False
        
    def _check_meta_tags_for_paywall(self, html_content: str) -> bool:
        """Check meta tags for paywall indicators."""
        for meta_tag in self.PAYWALL_META_TAGS:
            if f'property="{meta_tag}"' in html_content or f"property='{meta_tag}'" in html_content:
                return True
                
        return False
        
    def _check_registration_wall(self, content_lower: str) -> bool:
        """Check for registration/login walls."""
        registration_indicators = [
            "create an account to continue",
            "sign up to read",
            "register for free",
            "login to continue",
            "members get unlimited access"
        ]
        
        return any(indicator in content_lower for indicator in registration_indicators)
        
    def get_paywall_message(self, source: str, paywall_type: str) -> str:
        """Get user-friendly paywall message.
        
        Args:
            source: Source name
            paywall_type: Type of paywall detected
            
        Returns:
            User-friendly message about the paywall
        """
        messages = {
            "known_paywall": f"{source} typically requires a subscription",
            "header_detected": f"This article appears to be behind a paywall",
            "content_indicator": f"Subscription may be required for full access",
            "meta_tag": f"Premium content - subscription likely needed",
            "registration_wall": f"Registration or login required",
            "assumed_from_source": f"{source} often has paywalled content",
            "none": "",
            "check_failed": ""
        }
        
        return messages.get(paywall_type, "")