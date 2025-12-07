"""
YouTube Data API v3 tools for fetching channel/video information.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import json

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    YOUTUBE_API_AVAILABLE = True
except ImportError:
    YOUTUBE_API_AVAILABLE = False

import sys
sys.path.append('..')
from config.settings import get_settings


@dataclass
class VideoInfo:
    """Data class representing YouTube video information."""
    video_id: str
    title: str
    description: str
    published_at: str
    thumbnail_url: str
    tags: List[str]
    view_count: int = 0
    like_count: int = 0
    comment_count: int = 0
    
    @property
    def url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.video_id}"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "video_id": self.video_id,
            "title": self.title,
            "description": self.description,
            "published_at": self.published_at,
            "thumbnail_url": self.thumbnail_url,
            "tags": self.tags,
            "url": self.url,
            "view_count": self.view_count,
            "like_count": self.like_count,
            "comment_count": self.comment_count,
        }


class YouTubeTools:
    """
    Tools for interacting with YouTube Data API v3.
    Supports fetching latest videos, video details, and channel info.
    """
    
    def __init__(self, api_key: Optional[str] = None, channel_id: Optional[str] = None):
        settings = get_settings()
        self.api_key = api_key or settings.youtube.api_key
        self.channel_id = channel_id or settings.youtube.channel_id
        self._service = None
    
    @property
    def service(self):
        """Lazy initialization of YouTube API service."""
        if self._service is None:
            if not YOUTUBE_API_AVAILABLE:
                raise ImportError("google-api-python-client is required. Install with: pip install google-api-python-client")
            if not self.api_key:
                raise ValueError("YouTube API key is required. Set YOUTUBE_API_KEY in .env")
            self._service = build('youtube', 'v3', developerKey=self.api_key)
        return self._service
    
    def get_latest_videos(self, max_results: int = 5) -> List[VideoInfo]:
        """
        Fetch the latest videos from the configured YouTube channel.
        
        Args:
            max_results: Maximum number of videos to return (default 5)
            
        Returns:
            List of VideoInfo objects
        """
        if not self.channel_id:
            raise ValueError("YouTube channel ID is required. Set YOUTUBE_CHANNEL_ID in .env")
        
        try:
            # First, get the uploads playlist ID
            channel_response = self.service.channels().list(
                part='contentDetails',
                id=self.channel_id
            ).execute()
            
            if not channel_response.get('items'):
                return []
            
            uploads_playlist_id = channel_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
            
            # Get videos from uploads playlist
            playlist_response = self.service.playlistItems().list(
                part='snippet',
                playlistId=uploads_playlist_id,
                maxResults=max_results
            ).execute()
            
            videos = []
            for item in playlist_response.get('items', []):
                snippet = item['snippet']
                video_id = snippet['resourceId']['videoId']
                
                # Get detailed video info including stats
                video_details = self.get_video_details(video_id)
                if video_details:
                    videos.append(video_details)
            
            return videos
            
        except HttpError as e:
            print(f"YouTube API error: {e}")
            return []
    
    def get_video_details(self, video_id: str) -> Optional[VideoInfo]:
        """
        Get detailed information about a specific video.
        
        Args:
            video_id: YouTube video ID
            
        Returns:
            VideoInfo object or None if not found
        """
        try:
            response = self.service.videos().list(
                part='snippet,statistics',
                id=video_id
            ).execute()
            
            if not response.get('items'):
                return None
            
            item = response['items'][0]
            snippet = item['snippet']
            stats = item.get('statistics', {})
            
            # Get the best available thumbnail
            thumbnails = snippet.get('thumbnails', {})
            thumbnail_url = (
                thumbnails.get('maxres', {}).get('url') or
                thumbnails.get('high', {}).get('url') or
                thumbnails.get('medium', {}).get('url') or
                thumbnails.get('default', {}).get('url', '')
            )
            
            return VideoInfo(
                video_id=video_id,
                title=snippet.get('title', ''),
                description=snippet.get('description', ''),
                published_at=snippet.get('publishedAt', ''),
                thumbnail_url=thumbnail_url,
                tags=snippet.get('tags', []),
                view_count=int(stats.get('viewCount', 0)),
                like_count=int(stats.get('likeCount', 0)),
                comment_count=int(stats.get('commentCount', 0)),
            )
            
        except HttpError as e:
            print(f"YouTube API error: {e}")
            return None
    
    def get_channel_info(self) -> Optional[Dict[str, Any]]:
        """
        Get information about the configured channel.
        
        Returns:
            Dict with channel info or None
        """
        if not self.channel_id:
            return None
        
        try:
            response = self.service.channels().list(
                part='snippet,statistics',
                id=self.channel_id
            ).execute()
            
            if not response.get('items'):
                return None
            
            item = response['items'][0]
            snippet = item['snippet']
            stats = item['statistics']
            
            return {
                "title": snippet.get('title'),
                "description": snippet.get('description'),
                "subscriber_count": int(stats.get('subscriberCount', 0)),
                "video_count": int(stats.get('videoCount', 0)),
                "view_count": int(stats.get('viewCount', 0)),
            }
            
        except HttpError as e:
            print(f"YouTube API error: {e}")
            return None


# Tool functions for AutoGen agents
def get_latest_youtube_videos(max_results: int = 5) -> str:
    """
    Fetch the latest videos from your YouTube channel.
    Returns JSON string with video details.
    """
    tools = YouTubeTools()
    try:
        videos = tools.get_latest_videos(max_results)
        return json.dumps([v.to_dict() for v in videos], indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_youtube_video_details(video_id: str) -> str:
    """
    Get detailed information about a specific YouTube video.
    Returns JSON string with video details.
    """
    tools = YouTubeTools()
    try:
        video = tools.get_video_details(video_id)
        if video:
            return json.dumps(video.to_dict(), indent=2)
        return json.dumps({"error": "Video not found"})
    except Exception as e:
        return json.dumps({"error": str(e)})
