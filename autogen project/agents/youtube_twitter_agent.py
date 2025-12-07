"""
YouTube to Twitter Cross-Poster Agent.
Handles fetching YouTube videos and creating/posting tweets.
"""

from typing import List, Dict, Any, Callable
import json

from .base_agent import BaseContentAgent, PROMPTS, create_llm_config

import sys
sys.path.append('..')
from tools.youtube_tools import (
    get_latest_youtube_videos,
    get_youtube_video_details,
)
from tools.twitter_tools import (
    post_tweet,
    post_twitter_thread,
    draft_video_tweets,
)


class YouTubeTwitterAgent(BaseContentAgent):
    """
    Agent for cross-posting YouTube videos to Twitter/X.
    
    Capabilities:
    - Fetch latest videos from YouTube channel
    - Generate tweet drafts for video promotion
    - Post tweets (when auto-posting is enabled)
    - Create tweet threads for detailed promotion
    """
    
    def __init__(self):
        super().__init__(
            name="youtube_twitter_agent",
            system_prompt=PROMPTS["youtube_twitter"]
        )
    
    def get_tools(self) -> List[Callable]:
        """Get the list of tools available to this agent."""
        return [
            get_latest_youtube_videos,
            get_youtube_video_details,
            post_tweet,
            post_twitter_thread,
            draft_video_tweets,
        ]
    
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get JSON schemas for the agent's tools (for AutoGen function calling)."""
        return [
            {
                "name": "get_latest_youtube_videos",
                "description": "Fetch the latest videos from your YouTube channel. Returns JSON with video details including title, description, URL, and stats.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of videos to fetch (default 5)",
                            "default": 5
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "get_youtube_video_details",
                "description": "Get detailed information about a specific YouTube video by its ID.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "video_id": {
                            "type": "string",
                            "description": "YouTube video ID"
                        }
                    },
                    "required": ["video_id"]
                }
            },
            {
                "name": "post_tweet",
                "description": "Post a tweet to X (Twitter). If auto-posting is disabled, returns the draft for review.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Tweet text (max 280 characters)"
                        }
                    },
                    "required": ["text"]
                }
            },
            {
                "name": "post_twitter_thread",
                "description": "Post a thread (multiple connected tweets) to X (Twitter).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "tweets": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of tweet texts for the thread"
                        }
                    },
                    "required": ["tweets"]
                }
            },
            {
                "name": "draft_video_tweets",
                "description": "Generate multiple tweet draft variations for promoting a video.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Video title"
                        },
                        "url": {
                            "type": "string",
                            "description": "Video URL"
                        },
                        "key_points": {
                            "type": "string",
                            "description": "Comma-separated key points from the video"
                        }
                    },
                    "required": ["title", "url"]
                }
            }
        ]
    
    async def promote_latest_video(self) -> Dict[str, Any]:
        """
        High-level workflow: Promote the latest YouTube video on Twitter.
        
        Returns:
            Dict with promotion results
        """
        # Step 1: Get latest video
        videos_json = get_latest_youtube_videos(1)
        videos = json.loads(videos_json)
        
        if "error" in videos:
            return {"status": "error", "message": videos["error"]}
        
        if not videos:
            return {"status": "error", "message": "No videos found"}
        
        video = videos[0]
        
        # Step 2: Generate tweet drafts
        key_points = ", ".join(video.get("tags", [])[:5])
        drafts_json = draft_video_tweets(
            title=video["title"],
            url=video["url"],
            key_points=key_points
        )
        drafts = json.loads(drafts_json)
        
        # Step 3: Post the first draft (or save as draft if auto-post disabled)
        if drafts.get("drafts"):
            tweet_text = drafts["drafts"][0]
            result_json = post_tweet(tweet_text)
            result = json.loads(result_json)
            
            return {
                "status": "success",
                "video": video,
                "tweet_result": result,
                "other_drafts": drafts["drafts"][1:],
            }
        
        return {"status": "error", "message": "Failed to generate tweet drafts"}


def create_youtube_twitter_agent():
    """Factory function to create a configured YouTubeTwitterAgent."""
    return YouTubeTwitterAgent()
