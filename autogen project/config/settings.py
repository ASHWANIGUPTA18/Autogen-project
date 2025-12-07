"""
Configuration settings for the AutoGen Multi-Agent Content Creator System.
Loads from environment variables and .env file.
"""

import os
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


@dataclass
class LLMConfig:
    """LLM configuration for AutoGen agents."""
    model: str = "gpt-4o-mini"
    api_key: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000
    
    def __post_init__(self):
        self.api_key = self.api_key or os.getenv("OPENAI_API_KEY")
    
    def to_dict(self) -> dict:
        """Convert to AutoGen-compatible config dict."""
        return {
            "model": self.model,
            "api_key": self.api_key,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }


@dataclass
class YouTubeConfig:
    """YouTube Data API configuration."""
    api_key: Optional[str] = None
    channel_id: Optional[str] = None
    
    def __post_init__(self):
        self.api_key = self.api_key or os.getenv("YOUTUBE_API_KEY")
        self.channel_id = self.channel_id or os.getenv("YOUTUBE_CHANNEL_ID")


@dataclass
class TwitterConfig:
    """X (Twitter) API v2 configuration."""
    api_key: Optional[str] = None
    api_secret: Optional[str] = None
    access_token: Optional[str] = None
    access_token_secret: Optional[str] = None
    bearer_token: Optional[str] = None
    
    def __post_init__(self):
        self.api_key = self.api_key or os.getenv("TWITTER_API_KEY")
        self.api_secret = self.api_secret or os.getenv("TWITTER_API_SECRET")
        self.access_token = self.access_token or os.getenv("TWITTER_ACCESS_TOKEN")
        self.access_token_secret = self.access_token_secret or os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
        self.bearer_token = self.bearer_token or os.getenv("TWITTER_BEARER_TOKEN")


@dataclass
class InstagramConfig:
    """Instagram Graph API configuration."""
    access_token: Optional[str] = None
    account_id: Optional[str] = None
    
    def __post_init__(self):
        self.access_token = self.access_token or os.getenv("INSTAGRAM_ACCESS_TOKEN")
        self.account_id = self.account_id or os.getenv("INSTAGRAM_ACCOUNT_ID")


@dataclass
class RedditConfig:
    """Reddit API (PRAW) configuration."""
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    user_agent: str = "ContentCreatorBot/1.0"
    username: Optional[str] = None
    password: Optional[str] = None
    
    def __post_init__(self):
        self.client_id = self.client_id or os.getenv("REDDIT_CLIENT_ID")
        self.client_secret = self.client_secret or os.getenv("REDDIT_CLIENT_SECRET")
        self.user_agent = os.getenv("REDDIT_USER_AGENT", self.user_agent)
        self.username = self.username or os.getenv("REDDIT_USERNAME")
        self.password = self.password or os.getenv("REDDIT_PASSWORD")


@dataclass
class CrawlerConfig:
    """Web crawler / search configuration."""
    serp_api_key: Optional[str] = None
    max_results: int = 10
    timeout: int = 30
    
    def __post_init__(self):
        self.serp_api_key = self.serp_api_key or os.getenv("SERP_API_KEY")


@dataclass
class SchedulerConfig:
    """Content scheduling configuration."""
    timezone: str = "Asia/Kolkata"  # IST
    max_posts_per_day_per_platform: int = 2
    posting_hours_start: int = 9   # 9 AM
    posting_hours_end: int = 21    # 9 PM
    
    def __post_init__(self):
        self.timezone = os.getenv("SCHEDULER_TIMEZONE", self.timezone)
        self.max_posts_per_day_per_platform = int(
            os.getenv("MAX_POSTS_PER_DAY", str(self.max_posts_per_day_per_platform))
        )


@dataclass
class Settings:
    """Main settings container for all configurations."""
    llm: LLMConfig = field(default_factory=LLMConfig)
    youtube: YouTubeConfig = field(default_factory=YouTubeConfig)
    twitter: TwitterConfig = field(default_factory=TwitterConfig)
    instagram: InstagramConfig = field(default_factory=InstagramConfig)
    reddit: RedditConfig = field(default_factory=RedditConfig)
    crawler: CrawlerConfig = field(default_factory=CrawlerConfig)
    scheduler: SchedulerConfig = field(default_factory=SchedulerConfig)
    
    # Autonomy levels
    auto_post_tweets: bool = False  # If True, auto-posts without approval
    auto_reply_dms: bool = False    # If True, auto-replies to FAQs
    
    def __post_init__(self):
        self.auto_post_tweets = os.getenv("AUTO_POST_TWEETS", "false").lower() == "true"
        self.auto_reply_dms = os.getenv("AUTO_REPLY_DMS", "false").lower() == "true"


# Singleton instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create the singleton settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
