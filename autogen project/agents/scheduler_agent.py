"""
Content Scheduling Agent.
Manages content calendar and posting schedules across platforms.
"""

from typing import List, Dict, Any, Callable
import json
from datetime import datetime, timedelta

from .base_agent import BaseContentAgent, PROMPTS, create_llm_config

import sys
sys.path.append('..')
from tools.scheduler_tools import (
    schedule_content,
    get_content_schedule,
    get_available_posting_slots,
    generate_week_schedule,
)


class SchedulerAgent(BaseContentAgent):
    """
    Agent for managing content scheduling across platforms.
    
    Capabilities:
    - Schedule posts for specific times
    - Find optimal posting slots
    - Generate weekly content calendars
    - Manage posting constraints (daily limits, time windows)
    """
    
    def __init__(self):
        super().__init__(
            name="scheduler_agent",
            system_prompt=PROMPTS["scheduler"]
        )
    
    def get_tools(self) -> List[Callable]:
        """Get the list of tools available to this agent."""
        return [
            schedule_content,
            get_content_schedule,
            get_available_posting_slots,
            generate_week_schedule,
        ]
    
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get JSON schemas for the agent's tools."""
        return [
            {
                "name": "schedule_content",
                "description": "Schedule a post for a specific platform and time.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "platform": {
                            "type": "string",
                            "description": "Platform name (twitter, instagram, linkedin, etc.)",
                            "enum": ["twitter", "instagram", "linkedin", "youtube", "tiktok"]
                        },
                        "content": {
                            "type": "string",
                            "description": "Post content/copy"
                        },
                        "scheduled_time": {
                            "type": "string",
                            "description": "ISO format datetime (e.g., '2024-12-15T10:00:00')"
                        },
                        "link": {
                            "type": "string",
                            "description": "Optional link to include"
                        },
                        "hashtags": {
                            "type": "string",
                            "description": "Comma-separated hashtags"
                        }
                    },
                    "required": ["platform", "content", "scheduled_time"]
                }
            },
            {
                "name": "get_content_schedule",
                "description": "Get the current content schedule with optional filters.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "platform": {
                            "type": "string",
                            "description": "Filter by platform (optional)"
                        },
                        "days_ahead": {
                            "type": "integer",
                            "description": "Number of days to look ahead (default 7)",
                            "default": 7
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "get_available_posting_slots",
                "description": "Get available time slots for posting on a platform.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "platform": {
                            "type": "string",
                            "description": "Platform name"
                        },
                        "days": {
                            "type": "integer",
                            "description": "Number of days to look ahead (default 7)",
                            "default": 7
                        }
                    },
                    "required": ["platform"]
                }
            },
            {
                "name": "generate_week_schedule",
                "description": "Generate a weekly schedule from content ideas.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ideas_json": {
                            "type": "string",
                            "description": "JSON string with array of {title, content} objects"
                        },
                        "platforms": {
                            "type": "string",
                            "description": "Comma-separated platform names (default 'twitter,instagram')"
                        }
                    },
                    "required": ["ideas_json"]
                }
            }
        ]
    
    async def create_video_promotion_schedule(
        self,
        video_title: str,
        video_url: str,
        video_description: str = "",
        platforms: List[str] = None,
    ) -> Dict[str, Any]:
        """
        High-level workflow: Create a promotion schedule for a new video.
        
        Args:
            video_title: Video title
            video_url: Video URL
            video_description: Video description
            platforms: List of platforms to schedule for
            
        Returns:
            Dict with created schedule
        """
        platforms = platforms or ["twitter", "instagram"]
        scheduled_posts = []
        
        # Define promotion schedule: Day 0, Day 1, Day 3, Day 7
        promotion_days = [0, 1, 3, 7]
        
        # Different hooks for each post
        hooks = [
            f"🎬 Just dropped: {video_title}",
            f"In case you missed it: {video_title}",
            f"The response to this has been incredible! {video_title}",
            f"Still getting questions about this one: {video_title}",
        ]
        
        for platform in platforms:
            # Get available slots
            slots_json = get_available_posting_slots(platform, days=14)
            slots_data = json.loads(slots_json)
            
            if "error" in slots_data:
                continue
            
            slots = slots_data.get("slots", [])
            
            for i, day_offset in enumerate(promotion_days):
                if i >= len(hooks) or not slots:
                    break
                
                # Find a slot near the target day
                target_date = datetime.now() + timedelta(days=day_offset)
                
                best_slot = None
                for slot in slots:
                    slot_dt = datetime.fromisoformat(slot["datetime"])
                    if slot_dt.date() >= target_date.date():
                        best_slot = slot
                        break
                
                if best_slot:
                    # Create content for this platform
                    content = f"{hooks[i]}\n\n{video_url}"
                    if platform == "twitter":
                        content = content[:280]
                    
                    # Schedule the post
                    result_json = schedule_content(
                        platform=platform,
                        content=content,
                        scheduled_time=best_slot["datetime"],
                        link=video_url,
                    )
                    result = json.loads(result_json)
                    
                    if result.get("status") == "scheduled":
                        scheduled_posts.append(result.get("post"))
                        # Remove used slot
                        slots.remove(best_slot)
        
        return {
            "status": "success",
            "video_title": video_title,
            "posts_scheduled": len(scheduled_posts),
            "schedule": scheduled_posts,
        }
    
    async def get_weekly_overview(self) -> Dict[str, Any]:
        """
        Get an overview of the upcoming week's schedule.
        
        Returns:
            Dict with schedule overview
        """
        schedule_json = get_content_schedule(days_ahead=7)
        schedule = json.loads(schedule_json)
        
        if "error" in schedule:
            return {"status": "error", "message": schedule["error"]}
        
        posts = schedule.get("schedule", [])
        
        # Group by day
        by_day = {}
        for post in posts:
            dt = datetime.fromisoformat(post["scheduled_time"])
            day_key = dt.strftime("%A, %B %d")
            if day_key not in by_day:
                by_day[day_key] = []
            by_day[day_key].append({
                "time": dt.strftime("%I:%M %p"),
                "platform": post["platform"],
                "content_preview": post["content"][:50] + "..." if len(post["content"]) > 50 else post["content"],
            })
        
        # Count by platform
        by_platform = {}
        for post in posts:
            platform = post["platform"]
            by_platform[platform] = by_platform.get(platform, 0) + 1
        
        return {
            "status": "success",
            "total_posts": len(posts),
            "by_day": by_day,
            "by_platform": by_platform,
            "date_range": schedule.get("date_range"),
        }


def create_scheduler_agent():
    """Factory function to create a configured SchedulerAgent."""
    return SchedulerAgent()
