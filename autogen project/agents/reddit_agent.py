"""
Reddit Content Idea Finder Agent.
Discovers content ideas from Reddit discussions.
"""

from typing import List, Dict, Any, Callable
import json

from .base_agent import BaseContentAgent, PROMPTS, create_llm_config

import sys
sys.path.append('..')
from tools.reddit_tools import (
    find_reddit_content_ideas,
    search_subreddit,
    get_reddit_trending,
)


class RedditIdeaAgent(BaseContentAgent):
    """
    Agent for finding content ideas from Reddit.
    
    Capabilities:
    - Search subreddits for relevant discussions
    - Extract content ideas from high-engagement posts
    - Identify trending topics in niche communities
    - Convert Reddit threads into actionable content briefs
    """
    
    # Default subreddits for content creator topics
    CREATOR_SUBREDDITS = [
        "NewTubers",
        "YouTube",
        "youtubers",
        "ContentCreator",
        "Entrepreneur",
    ]
    
    # Tech/AI focused subreddits
    TECH_SUBREDDITS = [
        "artificial",
        "MachineLearning",
        "technology",
        "programming",
        "webdev",
    ]
    
    def __init__(self):
        super().__init__(
            name="reddit_idea_agent",
            system_prompt=PROMPTS["reddit_ideas"]
        )
    
    def get_tools(self) -> List[Callable]:
        """Get the list of tools available to this agent."""
        return [
            find_reddit_content_ideas,
            search_subreddit,
            get_reddit_trending,
        ]
    
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get JSON schemas for the agent's tools."""
        return [
            {
                "name": "find_reddit_content_ideas",
                "description": "Find content ideas from Reddit for a given topic. Searches multiple subreddits and extracts ideas from high-engagement posts.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "Topic to search for content ideas"
                        },
                        "max_ideas": {
                            "type": "integer",
                            "description": "Maximum number of ideas to return (default 15)",
                            "default": 15
                        }
                    },
                    "required": ["topic"]
                }
            },
            {
                "name": "search_subreddit",
                "description": "Search a specific subreddit for posts matching a query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "subreddit": {
                            "type": "string",
                            "description": "Subreddit name (without r/)"
                        },
                        "query": {
                            "type": "string",
                            "description": "Search query (optional, gets top posts if empty)"
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of posts to return (default 10)",
                            "default": 10
                        }
                    },
                    "required": ["subreddit"]
                }
            },
            {
                "name": "get_reddit_trending",
                "description": "Get trending topics from specified subreddits.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "subreddits": {
                            "type": "string",
                            "description": "Comma-separated list of subreddit names (optional)"
                        }
                    },
                    "required": []
                }
            }
        ]
    
    async def find_weekly_ideas(self, niche: str, count: int = 10) -> Dict[str, Any]:
        """
        High-level workflow: Find content ideas for the week.
        
        Args:
            niche: Content niche/topic
            count: Number of ideas to find
            
        Returns:
            Dict with curated content ideas
        """
        # Get ideas from Reddit
        ideas_json = find_reddit_content_ideas(niche, count)
        ideas_data = json.loads(ideas_json)
        
        if "error" in ideas_data:
            return {"status": "error", "message": ideas_data["error"]}
        
        ideas = ideas_data.get("ideas", [])
        
        # Categorize ideas by content type
        categorized = {
            "tutorials": [],
            "explainers": [],
            "comparisons": [],
            "stories": [],
            "other": [],
        }
        
        for idea in ideas:
            angle = idea.get("angle", "").lower()
            if "tutorial" in angle or "how-to" in angle:
                categorized["tutorials"].append(idea)
            elif "explainer" in angle or "q&a" in angle:
                categorized["explainers"].append(idea)
            elif "comparison" in angle or "list" in angle:
                categorized["comparisons"].append(idea)
            elif "story" in angle or "case" in angle:
                categorized["stories"].append(idea)
            else:
                categorized["other"].append(idea)
        
        # Get trending topics as additional inspiration
        trending_json = get_reddit_trending(",".join(self.CREATOR_SUBREDDITS[:3]))
        trending = json.loads(trending_json)
        
        return {
            "status": "success",
            "niche": niche,
            "total_ideas": len(ideas),
            "categorized_ideas": categorized,
            "trending_topics": trending.get("trending", [])[:5],
            "recommendations": self._generate_recommendations(categorized),
        }
    
    def _generate_recommendations(self, categorized: Dict[str, List]) -> List[str]:
        """Generate content recommendations based on found ideas."""
        recs = []
        
        # Find the category with most ideas
        max_cat = max(categorized.keys(), key=lambda k: len(categorized[k]))
        
        if categorized[max_cat]:
            recs.append(
                f"Strong interest in {max_cat} content - consider prioritizing "
                f"'{categorized[max_cat][0].get('title', 'N/A')}'"
            )
        
        # Check for tutorial demand
        if len(categorized["tutorials"]) >= 3:
            recs.append(
                "High demand for tutorial content - your audience wants practical how-tos"
            )
        
        # Check for comparison opportunities
        if categorized["comparisons"]:
            recs.append(
                "Comparison content performs well - consider 'X vs Y' style videos"
            )
        
        return recs
    
    def format_idea_for_scheduling(self, idea: Dict[str, Any]) -> Dict[str, str]:
        """
        Format a Reddit idea for scheduling.
        
        Args:
            idea: Raw idea dict from Reddit tools
            
        Returns:
            Formatted dict for scheduler
        """
        return {
            "title": idea.get("title", "Untitled"),
            "content": f"Video idea: {idea.get('title', '')}\n\nKey points: {', '.join(idea.get('key_points', [])[:3])}",
            "angle": idea.get("angle", "General"),
            "source": idea.get("source_url", ""),
        }


def create_reddit_agent():
    """Factory function to create a configured RedditIdeaAgent."""
    return RedditIdeaAgent()
