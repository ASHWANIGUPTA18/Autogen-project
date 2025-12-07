"""
Instagram Graph API tools for managing DMs and content.
Note: Instagram API requires a Facebook Business account and approved app.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
import json
import requests

import sys
sys.path.append('..')
from config.settings import get_settings


class DMCategory(Enum):
    """Categories for classifying Instagram DMs."""
    FAQ = "faq"
    COLLAB = "collab"
    SPAM = "spam"
    PERSONAL = "personal"
    UNKNOWN = "unknown"


@dataclass
class DirectMessage:
    """Data class representing an Instagram DM."""
    message_id: str
    sender_id: str
    sender_username: str
    text: str
    timestamp: str
    category: DMCategory = DMCategory.UNKNOWN
    suggested_reply: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "sender_id": self.sender_id,
            "sender_username": self.sender_username,
            "text": self.text,
            "timestamp": self.timestamp,
            "category": self.category.value,
            "suggested_reply": self.suggested_reply,
        }


class InstagramTools:
    """
    Tools for interacting with Instagram Graph API.
    Supports fetching and managing DMs, posting content.
    
    Note: This requires:
    1. A Facebook Business account
    2. An Instagram Professional account linked to it
    3. An approved Facebook App with Instagram Graph API access
    """
    
    # Common FAQ patterns and their auto-replies
    FAQ_TEMPLATES = {
        "collab": [
            "collab", "collaboration", "sponsor", "partnership", "work together",
            "paid promotion", "business inquiry", "brand deal"
        ],
        "pricing": [
            "price", "cost", "rate", "how much", "charge", "fee", "budget"
        ],
        "contact": [
            "email", "contact", "reach you", "get in touch", "business email"
        ],
        "content": [
            "how do you", "what software", "what camera", "what equipment",
            "tutorial", "how to"
        ],
    }
    
    FAQ_RESPONSES = {
        "collab": "Thanks for reaching out about collaboration! Please email me at [YOUR_EMAIL] with details about your brand and proposal. I'll get back to you within 48 hours! 🙏",
        "pricing": "Hi! For rates and packages, please send an email to [YOUR_EMAIL] with details about your project. Looking forward to hearing from you!",
        "contact": "You can reach me at [YOUR_EMAIL] for business inquiries. For general questions, I usually respond to DMs within a few days!",
        "content": "Great question! I cover a lot of this in my content. Check out my YouTube channel for detailed tutorials: [YOUR_YOUTUBE_URL]",
    }
    
    def __init__(
        self,
        access_token: Optional[str] = None,
        account_id: Optional[str] = None,
    ):
        settings = get_settings()
        self.access_token = access_token or settings.instagram.access_token
        self.account_id = account_id or settings.instagram.account_id
        self.base_url = "https://graph.facebook.com/v18.0"
    
    def _make_request(self, endpoint: str, method: str = "GET", data: dict = None) -> Optional[dict]:
        """Make a request to the Instagram Graph API."""
        url = f"{self.base_url}/{endpoint}"
        params = {"access_token": self.access_token}
        
        try:
            if method == "GET":
                response = requests.get(url, params=params)
            elif method == "POST":
                response = requests.post(url, params=params, json=data)
            else:
                return None
            
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Instagram API error: {e}")
            return None
    
    def get_conversations(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Fetch recent Instagram conversations.
        
        Args:
            limit: Maximum number of conversations to fetch
            
        Returns:
            List of conversation objects
        """
        if not self.account_id or not self.access_token:
            return []
        
        endpoint = f"{self.account_id}/conversations"
        result = self._make_request(f"{endpoint}?fields=participants,messages{{message,from,created_time}}&limit={limit}")
        
        if result and 'data' in result:
            return result['data']
        return []
    
    def get_messages(self, conversation_id: str) -> List[DirectMessage]:
        """
        Fetch messages from a specific conversation.
        
        Args:
            conversation_id: Instagram conversation ID
            
        Returns:
            List of DirectMessage objects
        """
        endpoint = f"{conversation_id}/messages"
        result = self._make_request(f"{endpoint}?fields=message,from,created_time")
        
        messages = []
        if result and 'data' in result:
            for msg in result['data']:
                dm = DirectMessage(
                    message_id=msg.get('id', ''),
                    sender_id=msg.get('from', {}).get('id', ''),
                    sender_username=msg.get('from', {}).get('username', 'unknown'),
                    text=msg.get('message', ''),
                    timestamp=msg.get('created_time', ''),
                )
                messages.append(dm)
        
        return messages
    
    def classify_message(self, text: str) -> tuple[DMCategory, str]:
        """
        Classify a DM and suggest a reply.
        
        Args:
            text: Message text
            
        Returns:
            Tuple of (category, suggested_reply)
        """
        text_lower = text.lower()
        
        # Check for spam indicators
        spam_indicators = ["free money", "click here", "win a", "congratulations you've won", "lottery"]
        if any(indicator in text_lower for indicator in spam_indicators):
            return DMCategory.SPAM, ""
        
        # Check FAQ patterns
        for category, patterns in self.FAQ_TEMPLATES.items():
            if any(pattern in text_lower for pattern in patterns):
                if category == "collab":
                    return DMCategory.COLLAB, self.FAQ_RESPONSES.get(category, "")
                return DMCategory.FAQ, self.FAQ_RESPONSES.get(category, "")
        
        # Check if it seems personal
        personal_indicators = ["love your", "fan", "inspired", "thank you", "amazing content", "helped me"]
        if any(indicator in text_lower for indicator in personal_indicators):
            return DMCategory.PERSONAL, ""
        
        return DMCategory.UNKNOWN, ""
    
    def send_message(self, recipient_id: str, message: str) -> bool:
        """
        Send a direct message reply.
        
        Args:
            recipient_id: Instagram user ID to send to
            message: Message text
            
        Returns:
            True if sent successfully
        """
        if not self.account_id or not self.access_token:
            return False
        
        endpoint = f"{self.account_id}/messages"
        data = {
            "recipient": {"id": recipient_id},
            "message": {"text": message},
        }
        
        result = self._make_request(endpoint, method="POST", data=data)
        return result is not None
    
    def process_dms(self, auto_reply: bool = False) -> Dict[str, Any]:
        """
        Process all recent DMs: classify and optionally auto-reply.
        
        Args:
            auto_reply: If True, auto-reply to FAQ messages
            
        Returns:
            Summary of processed DMs
        """
        conversations = self.get_conversations()
        
        summary = {
            "total": 0,
            "faq": [],
            "collab": [],
            "spam": [],
            "personal": [],
            "unknown": [],
            "auto_replied": 0,
        }
        
        for conv in conversations:
            messages = self.get_messages(conv.get('id', ''))
            
            for msg in messages:
                summary["total"] += 1
                category, suggested_reply = self.classify_message(msg.text)
                msg.category = category
                msg.suggested_reply = suggested_reply
                
                # Add to appropriate category
                category_key = category.value
                summary[category_key].append(msg.to_dict())
                
                # Auto-reply to FAQs if enabled
                if auto_reply and category == DMCategory.FAQ and suggested_reply:
                    if self.send_message(msg.sender_id, suggested_reply):
                        summary["auto_replied"] += 1
        
        return summary


# Tool functions for AutoGen agents
def get_instagram_dms(limit: int = 20) -> str:
    """
    Fetch and classify recent Instagram DMs.
    Returns JSON with categorized messages.
    """
    tools = InstagramTools()
    try:
        summary = tools.process_dms(auto_reply=False)
        return json.dumps(summary, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def process_instagram_dms_with_autoreply() -> str:
    """
    Process Instagram DMs and auto-reply to FAQs.
    Only works if AUTO_REPLY_DMS is enabled.
    Returns JSON summary of actions taken.
    """
    settings = get_settings()
    
    if not settings.auto_reply_dms:
        return json.dumps({
            "status": "disabled",
            "message": "Auto-reply is disabled. Set AUTO_REPLY_DMS=true to enable.",
        })
    
    tools = InstagramTools()
    try:
        summary = tools.process_dms(auto_reply=True)
        return json.dumps({
            "status": "processed",
            "summary": summary,
        })
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


def classify_dm_message(text: str) -> str:
    """
    Classify a single DM message.
    Returns JSON with category and suggested reply.
    """
    tools = InstagramTools()
    category, reply = tools.classify_message(text)
    return json.dumps({
        "category": category.value,
        "suggested_reply": reply,
    })
