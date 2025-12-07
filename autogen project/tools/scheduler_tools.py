"""
Content scheduling and calendar management tools.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import os

import sys
sys.path.append('..')
from config.settings import get_settings


class Platform(Enum):
    """Supported social media platforms."""
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"


class PostStatus(Enum):
    """Status of a scheduled post."""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


@dataclass
class ScheduledPost:
    """Data class representing a scheduled post."""
    post_id: str
    platform: Platform
    content: str
    scheduled_time: datetime
    status: PostStatus = PostStatus.DRAFT
    media_urls: List[str] = field(default_factory=list)
    hashtags: List[str] = field(default_factory=list)
    link: str = ""
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "post_id": self.post_id,
            "platform": self.platform.value,
            "content": self.content,
            "scheduled_time": self.scheduled_time.isoformat(),
            "status": self.status.value,
            "media_urls": self.media_urls,
            "hashtags": self.hashtags,
            "link": self.link,
            "notes": self.notes,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ScheduledPost':
        return cls(
            post_id=data["post_id"],
            platform=Platform(data["platform"]),
            content=data["content"],
            scheduled_time=datetime.fromisoformat(data["scheduled_time"]),
            status=PostStatus(data["status"]),
            media_urls=data.get("media_urls", []),
            hashtags=data.get("hashtags", []),
            link=data.get("link", ""),
            notes=data.get("notes", ""),
        )


@dataclass
class ContentSlot:
    """Data class representing a time slot for content."""
    date: datetime
    platform: Platform
    slot_type: str  # "primary", "secondary", "engagement"
    is_available: bool = True
    assigned_post_id: Optional[str] = None


class SchedulerTools:
    """
    Tools for scheduling and managing content across platforms.
    Handles calendar management, slot allocation, and schedule persistence.
    """
    
    def __init__(self, data_dir: str = "data"):
        self.settings = get_settings()
        self.data_dir = data_dir
        self.schedule_file = os.path.join(data_dir, "schedule.json")
        self._posts: Dict[str, ScheduledPost] = {}
        self._load_schedule()
    
    def _load_schedule(self):
        """Load schedule from file."""
        if os.path.exists(self.schedule_file):
            try:
                with open(self.schedule_file, 'r') as f:
                    data = json.load(f)
                    for post_data in data.get("posts", []):
                        post = ScheduledPost.from_dict(post_data)
                        self._posts[post.post_id] = post
            except Exception as e:
                print(f"Error loading schedule: {e}")
    
    def _save_schedule(self):
        """Save schedule to file."""
        os.makedirs(self.data_dir, exist_ok=True)
        try:
            data = {
                "posts": [post.to_dict() for post in self._posts.values()],
                "last_updated": datetime.now().isoformat(),
            }
            with open(self.schedule_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving schedule: {e}")
    
    def _generate_post_id(self) -> str:
        """Generate a unique post ID."""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _is_valid_slot(self, dt: datetime) -> bool:
        """Check if a datetime is within allowed posting hours."""
        hour = dt.hour
        return self.settings.scheduler.posting_hours_start <= hour < self.settings.scheduler.posting_hours_end
    
    def _count_posts_on_day(self, date: datetime, platform: Platform) -> int:
        """Count scheduled posts for a platform on a specific day."""
        count = 0
        for post in self._posts.values():
            if (post.platform == platform and
                post.scheduled_time.date() == date.date() and
                post.status in [PostStatus.DRAFT, PostStatus.SCHEDULED]):
                count += 1
        return count
    
    def get_available_slots(
        self,
        platform: Platform,
        start_date: datetime = None,
        days: int = 7,
    ) -> List[ContentSlot]:
        """
        Get available time slots for posting on a platform.
        
        Args:
            platform: Target platform
            start_date: Start date (defaults to today)
            days: Number of days to look ahead
            
        Returns:
            List of available ContentSlot objects
        """
        start_date = start_date or datetime.now()
        slots = []
        
        for day_offset in range(days):
            current_date = start_date + timedelta(days=day_offset)
            posts_on_day = self._count_posts_on_day(current_date, platform)
            
            if posts_on_day < self.settings.scheduler.max_posts_per_day_per_platform:
                # Add morning slot (10 AM)
                morning_slot = current_date.replace(hour=10, minute=0, second=0, microsecond=0)
                if morning_slot > datetime.now():
                    slots.append(ContentSlot(
                        date=morning_slot,
                        platform=platform,
                        slot_type="primary",
                        is_available=True,
                    ))
                
                # Add evening slot (6 PM)
                if posts_on_day < self.settings.scheduler.max_posts_per_day_per_platform - 1:
                    evening_slot = current_date.replace(hour=18, minute=0, second=0, microsecond=0)
                    if evening_slot > datetime.now():
                        slots.append(ContentSlot(
                            date=evening_slot,
                            platform=platform,
                            slot_type="secondary",
                            is_available=True,
                        ))
        
        return slots
    
    def schedule_post(
        self,
        platform: str,
        content: str,
        scheduled_time: str,
        link: str = "",
        hashtags: List[str] = None,
        notes: str = "",
    ) -> ScheduledPost:
        """
        Schedule a new post.
        
        Args:
            platform: Platform name (twitter, instagram, etc.)
            content: Post content
            scheduled_time: ISO format datetime string
            link: Optional link to include
            hashtags: Optional list of hashtags
            notes: Optional notes
            
        Returns:
            Created ScheduledPost object
        """
        post = ScheduledPost(
            post_id=self._generate_post_id(),
            platform=Platform(platform.lower()),
            content=content,
            scheduled_time=datetime.fromisoformat(scheduled_time),
            status=PostStatus.SCHEDULED,
            hashtags=hashtags or [],
            link=link,
            notes=notes,
        )
        
        self._posts[post.post_id] = post
        self._save_schedule()
        
        return post
    
    def get_schedule(
        self,
        platform: str = None,
        start_date: str = None,
        end_date: str = None,
        status: str = None,
    ) -> List[ScheduledPost]:
        """
        Get scheduled posts with optional filters.
        
        Args:
            platform: Filter by platform
            start_date: Filter by start date (ISO format)
            end_date: Filter by end date (ISO format)
            status: Filter by status
            
        Returns:
            List of matching ScheduledPost objects
        """
        posts = list(self._posts.values())
        
        if platform:
            posts = [p for p in posts if p.platform.value == platform.lower()]
        
        if start_date:
            start = datetime.fromisoformat(start_date)
            posts = [p for p in posts if p.scheduled_time >= start]
        
        if end_date:
            end = datetime.fromisoformat(end_date)
            posts = [p for p in posts if p.scheduled_time <= end]
        
        if status:
            posts = [p for p in posts if p.status.value == status.lower()]
        
        # Sort by scheduled time
        posts.sort(key=lambda p: p.scheduled_time)
        
        return posts
    
    def update_post_status(self, post_id: str, status: str) -> Optional[ScheduledPost]:
        """
        Update the status of a scheduled post.
        
        Args:
            post_id: Post ID
            status: New status
            
        Returns:
            Updated post or None if not found
        """
        if post_id in self._posts:
            self._posts[post_id].status = PostStatus(status.lower())
            self._save_schedule()
            return self._posts[post_id]
        return None
    
    def delete_post(self, post_id: str) -> bool:
        """
        Delete a scheduled post.
        
        Args:
            post_id: Post ID
            
        Returns:
            True if deleted, False if not found
        """
        if post_id in self._posts:
            del self._posts[post_id]
            self._save_schedule()
            return True
        return False
    
    def get_due_posts(self) -> List[ScheduledPost]:
        """
        Get posts that are due to be published now.
        
        Returns:
            List of posts due for publishing
        """
        now = datetime.now()
        due = []
        
        for post in self._posts.values():
            if (post.status == PostStatus.SCHEDULED and
                post.scheduled_time <= now):
                due.append(post)
        
        return due
    
    def generate_weekly_schedule(
        self,
        content_ideas: List[Dict[str, str]],
        platforms: List[str] = None,
    ) -> List[ScheduledPost]:
        """
        Generate a weekly content schedule from ideas.
        
        Args:
            content_ideas: List of content ideas with 'title' and 'content' keys
            platforms: List of platforms to schedule for
            
        Returns:
            List of created ScheduledPost objects
        """
        platforms = platforms or ["twitter", "instagram"]
        created_posts = []
        
        start_date = datetime.now() + timedelta(days=1)  # Start tomorrow
        
        for idea in content_ideas:
            for platform_name in platforms:
                try:
                    platform = Platform(platform_name.lower())
                except ValueError:
                    continue
                
                # Get next available slot
                slots = self.get_available_slots(platform, start_date, days=14)
                
                if slots:
                    slot = slots[0]
                    
                    # Adapt content for platform
                    content = idea.get("content", idea.get("title", ""))
                    if platform == Platform.TWITTER:
                        content = content[:280]
                    
                    post = self.schedule_post(
                        platform=platform_name,
                        content=content,
                        scheduled_time=slot.date.isoformat(),
                        notes=f"Based on idea: {idea.get('title', 'N/A')}",
                    )
                    
                    created_posts.append(post)
                    
                    # Move start date forward to avoid clustering
                    start_date = slot.date + timedelta(hours=12)
        
        return created_posts


# Tool functions for AutoGen agents
def schedule_content(
    platform: str,
    content: str,
    scheduled_time: str,
    link: str = "",
    hashtags: str = "",
) -> str:
    """
    Schedule a post for a specific platform.
    hashtags: comma-separated string
    scheduled_time: ISO format datetime (e.g., "2024-12-15T10:00:00")
    Returns JSON with scheduled post details.
    """
    tools = SchedulerTools()
    try:
        tags = [h.strip() for h in hashtags.split(",") if h.strip()] if hashtags else []
        post = tools.schedule_post(
            platform=platform,
            content=content,
            scheduled_time=scheduled_time,
            link=link,
            hashtags=tags,
        )
        return json.dumps({
            "status": "scheduled",
            "post": post.to_dict(),
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_content_schedule(
    platform: str = "",
    days_ahead: int = 7,
) -> str:
    """
    Get the current content schedule.
    Returns JSON with scheduled posts.
    """
    tools = SchedulerTools()
    try:
        start = datetime.now()
        end = start + timedelta(days=days_ahead)
        
        posts = tools.get_schedule(
            platform=platform if platform else None,
            start_date=start.isoformat(),
            end_date=end.isoformat(),
        )
        
        return json.dumps({
            "schedule": [p.to_dict() for p in posts],
            "total_posts": len(posts),
            "date_range": {
                "start": start.isoformat(),
                "end": end.isoformat(),
            },
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_available_posting_slots(platform: str, days: int = 7) -> str:
    """
    Get available time slots for posting on a platform.
    Returns JSON with available slots.
    """
    tools = SchedulerTools()
    try:
        platform_enum = Platform(platform.lower())
        slots = tools.get_available_slots(platform_enum, days=days)
        
        return json.dumps({
            "platform": platform,
            "slots": [
                {
                    "datetime": slot.date.isoformat(),
                    "slot_type": slot.slot_type,
                }
                for slot in slots
            ],
            "total_available": len(slots),
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def generate_week_schedule(ideas_json: str, platforms: str = "twitter,instagram") -> str:
    """
    Generate a weekly schedule from content ideas.
    ideas_json: JSON string with array of {title, content} objects
    platforms: comma-separated platform names
    Returns JSON with created schedule.
    """
    tools = SchedulerTools()
    try:
        ideas = json.loads(ideas_json)
        platform_list = [p.strip() for p in platforms.split(",")]
        
        posts = tools.generate_weekly_schedule(ideas, platform_list)
        
        return json.dumps({
            "status": "created",
            "posts_created": len(posts),
            "schedule": [p.to_dict() for p in posts],
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})
