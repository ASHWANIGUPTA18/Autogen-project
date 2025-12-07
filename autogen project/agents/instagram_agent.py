"""
Instagram DM Management Agent.
Handles fetching, classifying, and responding to Instagram DMs.
"""

from typing import List, Dict, Any, Callable
import json

from .base_agent import BaseContentAgent, PROMPTS, create_llm_config

import sys
sys.path.append('..')
from tools.instagram_tools import (
    get_instagram_dms,
    process_instagram_dms_with_autoreply,
    classify_dm_message,
)


class InstagramDMAgent(BaseContentAgent):
    """
    Agent for managing Instagram direct messages.
    
    Capabilities:
    - Fetch and classify incoming DMs
    - Auto-reply to FAQ messages (when enabled)
    - Generate suggested replies for complex messages
    - Create daily DM summary reports
    """
    
    def __init__(self):
        super().__init__(
            name="instagram_dm_agent",
            system_prompt=PROMPTS["instagram_dm"]
        )
    
    def get_tools(self) -> List[Callable]:
        """Get the list of tools available to this agent."""
        return [
            get_instagram_dms,
            process_instagram_dms_with_autoreply,
            classify_dm_message,
        ]
    
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get JSON schemas for the agent's tools."""
        return [
            {
                "name": "get_instagram_dms",
                "description": "Fetch and classify recent Instagram DMs. Returns categorized messages (FAQ, collab, spam, personal).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of conversations to fetch (default 20)",
                            "default": 20
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "process_instagram_dms_with_autoreply",
                "description": "Process Instagram DMs and auto-reply to FAQ messages. Only works if AUTO_REPLY_DMS is enabled in settings.",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "classify_dm_message",
                "description": "Classify a single DM message into categories (faq, collab, spam, personal) and get a suggested reply.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "The message text to classify"
                        }
                    },
                    "required": ["text"]
                }
            }
        ]
    
    async def process_daily_dms(self) -> Dict[str, Any]:
        """
        High-level workflow: Process and summarize daily DMs.
        
        Returns:
            Dict with processing summary
        """
        # Get all DMs with classification
        dms_json = get_instagram_dms(20)
        dms = json.loads(dms_json)
        
        if "error" in dms:
            return {"status": "error", "message": dms["error"]}
        
        # Create summary
        summary = {
            "total_messages": dms.get("total", 0),
            "faq_count": len(dms.get("faq", [])),
            "collab_count": len(dms.get("collab", [])),
            "spam_count": len(dms.get("spam", [])),
            "personal_count": len(dms.get("personal", [])),
            "unknown_count": len(dms.get("unknown", [])),
        }
        
        # List collabs for review
        collabs_for_review = []
        for msg in dms.get("collab", []):
            collabs_for_review.append({
                "sender": msg.get("sender_username"),
                "message_preview": msg.get("text", "")[:100],
                "suggested_reply": msg.get("suggested_reply"),
            })
        
        return {
            "status": "success",
            "summary": summary,
            "collabs_for_review": collabs_for_review,
            "action_items": self._generate_action_items(summary),
        }
    
    def _generate_action_items(self, summary: Dict[str, int]) -> List[str]:
        """Generate action items based on DM summary."""
        actions = []
        
        if summary["collab_count"] > 0:
            actions.append(f"Review {summary['collab_count']} collaboration request(s)")
        
        if summary["personal_count"] > 0:
            actions.append(f"Consider responding to {summary['personal_count']} personal message(s)")
        
        if summary["unknown_count"] > 3:
            actions.append(f"Manually review {summary['unknown_count']} unclassified messages")
        
        return actions
    
    def generate_reply_suggestion(self, message: str, category: str) -> str:
        """
        Generate a reply suggestion based on message category.
        
        Args:
            message: Original message
            category: Message category (faq, collab, personal, etc.)
            
        Returns:
            Suggested reply text
        """
        if category == "collab":
            return (
                "Hi! Thanks for reaching out about a potential collaboration. "
                "I'd love to learn more about your brand and what you have in mind. "
                "Could you share:\n"
                "1. Your brand/product details\n"
                "2. Type of collaboration you're interested in\n"
                "3. Timeline and budget range\n\n"
                "Looking forward to hearing more!"
            )
        elif category == "personal":
            return (
                "Thanks so much for the kind words! I really appreciate you "
                "taking the time to reach out. Messages like yours keep me motivated! 🙏"
            )
        elif category == "faq":
            return (
                "Thanks for your question! This is something I get asked often. "
                "Check out [relevant content link] where I cover this in detail. "
                "Let me know if you have any follow-up questions!"
            )
        else:
            return ""


def create_instagram_dm_agent():
    """Factory function to create a configured InstagramDMAgent."""
    return InstagramDMAgent()
