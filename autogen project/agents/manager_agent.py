"""
Manager / Orchestrator Agent.
Coordinates all specialized agents and handles high-level tasks.
"""

from typing import List, Dict, Any, Optional
import json
import asyncio

from .base_agent import BaseContentAgent, PROMPTS, create_llm_config
from .youtube_twitter_agent import YouTubeTwitterAgent
from .instagram_agent import InstagramDMAgent
from .reddit_agent import RedditIdeaAgent
from .scheduler_agent import SchedulerAgent
from .crawler_agent import ResearchCrawlerAgent


class ManagerAgent(BaseContentAgent):
    """
    Orchestrator agent that coordinates all specialized agents.
    
    This is the central brain of the multi-agent system. It:
    1. Understands high-level user goals
    2. Breaks them down into subtasks
    3. Delegates to specialized agents
    4. Coordinates results and reports back
    """
    
    def __init__(self):
        super().__init__(
            name="manager_agent",
            system_prompt=PROMPTS["manager"]
        )
        
        # Initialize specialized agents
        self.youtube_twitter = YouTubeTwitterAgent()
        self.instagram = InstagramDMAgent()
        self.reddit = RedditIdeaAgent()
        self.scheduler = SchedulerAgent()
        self.crawler = ResearchCrawlerAgent()
    
    def get_agents(self) -> Dict[str, BaseContentAgent]:
        """Get all specialized agents."""
        return {
            "youtube_twitter": self.youtube_twitter,
            "instagram": self.instagram,
            "reddit": self.reddit,
            "scheduler": self.scheduler,
            "crawler": self.crawler,
        }
    
    async def handle_task(self, task: str) -> Dict[str, Any]:
        """
        Handle a high-level task by delegating to appropriate agents.
        
        Args:
            task: Natural language task description
            
        Returns:
            Dict with results from all involved agents
        """
        task_lower = task.lower()
        results = {"task": task, "actions": []}
        
        # Determine which agents should handle this task
        if any(kw in task_lower for kw in ["youtube", "video", "promote", "twitter", "tweet"]):
            result = await self._handle_video_promotion(task)
            results["actions"].append({"agent": "youtube_twitter", "result": result})
        
        if any(kw in task_lower for kw in ["instagram", "dm", "message"]):
            result = await self._handle_instagram_dms()
            results["actions"].append({"agent": "instagram", "result": result})
        
        if any(kw in task_lower for kw in ["reddit", "idea", "content idea"]):
            result = await self._handle_reddit_ideas(task)
            results["actions"].append({"agent": "reddit", "result": result})
        
        if any(kw in task_lower for kw in ["schedule", "calendar", "plan"]):
            result = await self._handle_scheduling(task)
            results["actions"].append({"agent": "scheduler", "result": result})
        
        if any(kw in task_lower for kw in ["research", "search", "crawl", "find information"]):
            result = await self._handle_research(task)
            results["actions"].append({"agent": "crawler", "result": result})
        
        # Generate summary
        results["summary"] = self._generate_summary(results["actions"])
        
        return results
    
    async def _handle_video_promotion(self, task: str) -> Dict[str, Any]:
        """Handle video promotion tasks."""
        return await self.youtube_twitter.promote_latest_video()
    
    async def _handle_instagram_dms(self) -> Dict[str, Any]:
        """Handle Instagram DM processing."""
        return await self.instagram.process_daily_dms()
    
    async def _handle_reddit_ideas(self, task: str) -> Dict[str, Any]:
        """Handle Reddit idea finding."""
        # Extract topic from task (simple approach - LLM would do better)
        topic = task.replace("find", "").replace("ideas", "").replace("reddit", "").strip()
        if not topic or len(topic) < 3:
            topic = "content creation"
        return await self.reddit.find_weekly_ideas(topic, count=10)
    
    async def _handle_scheduling(self, task: str) -> Dict[str, Any]:
        """Handle scheduling tasks."""
        return await self.scheduler.get_weekly_overview()
    
    async def _handle_research(self, task: str) -> Dict[str, Any]:
        """Handle research tasks."""
        # Extract topic from task
        topic = task.replace("research", "").replace("search", "").strip()
        if not topic or len(topic) < 3:
            topic = "AI content creation"
        return await self.crawler.create_content_brief(topic)
    
    def _generate_summary(self, actions: List[Dict]) -> str:
        """Generate a summary of all actions taken."""
        if not actions:
            return "No specific actions were taken. Please provide a more specific task."
        
        summaries = []
        for action in actions:
            agent = action["agent"]
            result = action.get("result", {})
            status = result.get("status", "unknown")
            
            if agent == "youtube_twitter":
                if status == "success":
                    summaries.append("✅ Promoted latest YouTube video on Twitter")
                else:
                    summaries.append(f"⚠️ Video promotion: {result.get('message', 'Unknown issue')}")
            
            elif agent == "instagram":
                if status == "success":
                    summary = result.get("summary", {})
                    summaries.append(
                        f"✅ Processed {summary.get('total_messages', 0)} Instagram DMs "
                        f"({summary.get('collab_count', 0)} collabs to review)"
                    )
                else:
                    summaries.append("⚠️ Instagram DM processing encountered an issue")
            
            elif agent == "reddit":
                if status == "success":
                    summaries.append(f"✅ Found {result.get('total_ideas', 0)} content ideas from Reddit")
                else:
                    summaries.append("⚠️ Reddit idea finding encountered an issue")
            
            elif agent == "scheduler":
                if status == "success":
                    summaries.append(f"✅ Schedule overview: {result.get('total_posts', 0)} posts planned")
                else:
                    summaries.append("⚠️ Schedule retrieval encountered an issue")
            
            elif agent == "crawler":
                if status == "success":
                    summaries.append("✅ Research brief created")
                else:
                    summaries.append("⚠️ Research encountered an issue")
        
        return "\n".join(summaries)
    
    async def run_daily_routine(self) -> Dict[str, Any]:
        """
        Run the daily automation routine.
        
        This includes:
        1. Process Instagram DMs
        2. Check for new YouTube videos to promote
        3. Refresh Reddit ideas
        4. Review schedule for the day
        """
        results = {
            "routine": "daily",
            "timestamp": None,
            "actions": [],
        }
        
        from datetime import datetime
        results["timestamp"] = datetime.now().isoformat()
        
        # 1. Process Instagram DMs
        try:
            dm_result = await self._handle_instagram_dms()
            results["actions"].append({"agent": "instagram", "result": dm_result})
        except Exception as e:
            results["actions"].append({"agent": "instagram", "error": str(e)})
        
        # 2. Check for new videos to promote
        try:
            video_result = await self._handle_video_promotion("promote latest video")
            results["actions"].append({"agent": "youtube_twitter", "result": video_result})
        except Exception as e:
            results["actions"].append({"agent": "youtube_twitter", "error": str(e)})
        
        # 3. Get schedule overview
        try:
            schedule_result = await self._handle_scheduling("get schedule")
            results["actions"].append({"agent": "scheduler", "result": schedule_result})
        except Exception as e:
            results["actions"].append({"agent": "scheduler", "error": str(e)})
        
        results["summary"] = self._generate_summary(results["actions"])
        
        return results
    
    async def run_weekly_planning(self, niche: str = "content creation") -> Dict[str, Any]:
        """
        Run weekly content planning workflow.
        
        This includes:
        1. Find new content ideas from Reddit
        2. Research trending topics
        3. Generate a weekly schedule
        """
        results = {
            "routine": "weekly_planning",
            "niche": niche,
            "actions": [],
        }
        
        # 1. Find Reddit ideas
        try:
            ideas_result = await self.reddit.find_weekly_ideas(niche, count=15)
            results["actions"].append({"agent": "reddit", "result": ideas_result})
            
            # Extract ideas for scheduling
            ideas = []
            if ideas_result.get("status") == "success":
                for category, cat_ideas in ideas_result.get("categorized_ideas", {}).items():
                    for idea in cat_ideas[:3]:  # Take top 3 from each category
                        ideas.append(self.reddit.format_idea_for_scheduling(idea))
            
            # 2. Generate schedule from ideas
            if ideas:
                from tools.scheduler_tools import generate_week_schedule
                schedule_json = generate_week_schedule(
                    json.dumps(ideas),
                    "twitter,instagram"
                )
                schedule_result = json.loads(schedule_json)
                results["actions"].append({"agent": "scheduler", "result": schedule_result})
        
        except Exception as e:
            results["actions"].append({"error": str(e)})
        
        results["summary"] = self._generate_summary(results["actions"])
        
        return results


def create_manager_agent():
    """Factory function to create a configured ManagerAgent."""
    return ManagerAgent()
