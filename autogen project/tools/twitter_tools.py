"""
X (Twitter) API v2 tools for posting tweets and managing content.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import json

try:
    import tweepy
    TWEEPY_AVAILABLE = True
except ImportError:
    TWEEPY_AVAILABLE = False

import sys
sys.path.append('..')
from config.settings import get_settings


@dataclass
class TweetResult:
    """Data class representing a posted tweet."""
    tweet_id: str
    text: str
    url: str
    created_at: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tweet_id": self.tweet_id,
            "text": self.text,
            "url": self.url,
            "created_at": self.created_at,
        }


class TwitterTools:
    """
    Tools for interacting with X (Twitter) API v2.
    Supports posting tweets, threads, and managing content.
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        access_token: Optional[str] = None,
        access_token_secret: Optional[str] = None,
        bearer_token: Optional[str] = None,
    ):
        settings = get_settings()
        self.api_key = api_key or settings.twitter.api_key
        self.api_secret = api_secret or settings.twitter.api_secret
        self.access_token = access_token or settings.twitter.access_token
        self.access_token_secret = access_token_secret or settings.twitter.access_token_secret
        self.bearer_token = bearer_token or settings.twitter.bearer_token
        self._client = None
        self._api = None
    
    @property
    def client(self) -> 'tweepy.Client':
        """Lazy initialization of Tweepy v2 client."""
        if self._client is None:
            if not TWEEPY_AVAILABLE:
                raise ImportError("tweepy is required. Install with: pip install tweepy")
            
            self._client = tweepy.Client(
                bearer_token=self.bearer_token,
                consumer_key=self.api_key,
                consumer_secret=self.api_secret,
                access_token=self.access_token,
                access_token_secret=self.access_token_secret,
            )
        return self._client
    
    def post_tweet(self, text: str, reply_to: Optional[str] = None) -> Optional[TweetResult]:
        """
        Post a single tweet.
        
        Args:
            text: Tweet text (max 280 characters)
            reply_to: Tweet ID to reply to (optional)
            
        Returns:
            TweetResult object or None if failed
        """
        if len(text) > 280:
            text = text[:277] + "..."
        
        try:
            if reply_to:
                response = self.client.create_tweet(
                    text=text,
                    in_reply_to_tweet_id=reply_to
                )
            else:
                response = self.client.create_tweet(text=text)
            
            if response.data:
                tweet_id = response.data['id']
                return TweetResult(
                    tweet_id=tweet_id,
                    text=text,
                    url=f"https://twitter.com/i/web/status/{tweet_id}",
                    created_at=str(response.data.get('created_at', '')),
                )
            return None
            
        except Exception as e:
            print(f"Twitter API error: {e}")
            return None
    
    def post_thread(self, tweets: List[str]) -> List[TweetResult]:
        """
        Post a thread (multiple tweets in sequence).
        
        Args:
            tweets: List of tweet texts
            
        Returns:
            List of TweetResult objects for successfully posted tweets
        """
        results = []
        reply_to = None
        
        for tweet_text in tweets:
            result = self.post_tweet(tweet_text, reply_to=reply_to)
            if result:
                results.append(result)
                reply_to = result.tweet_id
            else:
                break  # Stop if one fails
        
        return results
    
    def generate_tweet_for_video(
        self,
        title: str,
        url: str,
        description: str = "",
        tags: List[str] = None,
    ) -> str:
        """
        Generate a tweet text for promoting a YouTube video.
        This is a template-based generator; LLM will create better versions.
        
        Args:
            title: Video title
            url: Video URL
            description: Video description (optional)
            tags: List of relevant tags
            
        Returns:
            Generated tweet text
        """
        tags = tags or []
        
        # Create hashtags from first 3 tags
        hashtags = " ".join([f"#{tag.replace(' ', '')}" for tag in tags[:3]])
        
        # Base tweet format
        tweet = f"🎬 New video!\n\n{title}\n\n{url}"
        
        # Add hashtags if space allows
        if len(tweet) + len(hashtags) + 2 <= 280:
            tweet += f"\n\n{hashtags}"
        
        return tweet[:280]
    
    def draft_tweet_variations(
        self,
        title: str,
        url: str,
        key_points: List[str] = None,
    ) -> List[str]:
        """
        Generate multiple tweet draft variations for A/B testing.
        
        Args:
            title: Content title
            url: Link to content
            key_points: Key points to highlight
            
        Returns:
            List of tweet draft variations
        """
        key_points = key_points or []
        
        drafts = [
            # Direct announcement
            f"🆕 Just dropped: {title}\n\nWatch now 👇\n{url}",
            
            # Question hook
            f"Ever wondered about {title.lower().replace('how to ', '').split('|')[0].strip()}?\n\nI break it down here:\n{url}",
            
            # Value-first
            f"In this video, I cover:\n" + "\n".join([f"✅ {p}" for p in key_points[:3]]) + f"\n\n{url}" if key_points else f"Check out my latest:\n{url}",
        ]
        
        return [d[:280] for d in drafts]


# Tool functions for AutoGen agents
def post_tweet(text: str) -> str:
    """
    Post a tweet to X (Twitter).
    Returns JSON with tweet details or error.
    """
    settings = get_settings()
    
    # Check if auto-posting is enabled
    if not settings.auto_post_tweets:
        return json.dumps({
            "status": "draft",
            "message": "Auto-posting is disabled. Tweet saved as draft.",
            "draft_text": text,
            "action_required": "Review and manually approve posting, or set AUTO_POST_TWEETS=true",
        })
    
    tools = TwitterTools()
    try:
        result = tools.post_tweet(text)
        if result:
            return json.dumps({
                "status": "posted",
                "tweet": result.to_dict()
            })
        return json.dumps({"status": "failed", "error": "Failed to post tweet"})
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


def post_twitter_thread(tweets: List[str]) -> str:
    """
    Post a thread (multiple tweets) to X (Twitter).
    Returns JSON with thread details or error.
    """
    settings = get_settings()
    
    if not settings.auto_post_tweets:
        return json.dumps({
            "status": "draft",
            "message": "Auto-posting is disabled. Thread saved as draft.",
            "draft_tweets": tweets,
        })
    
    tools = TwitterTools()
    try:
        results = tools.post_thread(tweets)
        return json.dumps({
            "status": "posted",
            "tweets": [r.to_dict() for r in results],
            "thread_length": len(results),
        })
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


def draft_video_tweets(title: str, url: str, key_points: str = "") -> str:
    """
    Generate multiple tweet drafts for a video promotion.
    key_points should be comma-separated.
    Returns JSON with draft variations.
    """
    tools = TwitterTools()
    points = [p.strip() for p in key_points.split(",") if p.strip()] if key_points else []
    drafts = tools.draft_tweet_variations(title, url, points)
    return json.dumps({
        "drafts": drafts,
        "count": len(drafts),
    })
