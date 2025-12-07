"""
Research Crawler Agent.
Conducts web research and compiles briefs for content creation.
"""

from typing import List, Dict, Any, Callable
import json

from .base_agent import BaseContentAgent, PROMPTS, create_llm_config

import sys
sys.path.append('..')
from tools.crawler_tools import (
    search_web,
    crawl_webpage,
    research_topic,
)


class ResearchCrawlerAgent(BaseContentAgent):
    """
    Agent for conducting web research and compiling content briefs.
    
    Capabilities:
    - Search the web for information on topics
    - Crawl and extract content from web pages
    - Compile research briefs with key findings
    - Extract statistics, quotes, and sources
    """
    
    def __init__(self):
        super().__init__(
            name="research_crawler_agent",
            system_prompt=PROMPTS["research_crawler"]
        )
    
    def get_tools(self) -> List[Callable]:
        """Get the list of tools available to this agent."""
        return [
            search_web,
            crawl_webpage,
            research_topic,
        ]
    
    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get JSON schemas for the agent's tools."""
        return [
            {
                "name": "search_web",
                "description": "Search the web for a query. Returns search results with titles, URLs, and snippets.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query"
                        },
                        "num_results": {
                            "type": "integer",
                            "description": "Number of results to return (default 10)",
                            "default": 10
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "crawl_webpage",
                "description": "Crawl a web page and extract its content, headings, and key points.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "URL to crawl"
                        }
                    },
                    "required": ["url"]
                }
            },
            {
                "name": "research_topic",
                "description": "Conduct comprehensive research on a topic. Searches the web, crawls relevant pages, and compiles a research brief.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "topic": {
                            "type": "string",
                            "description": "Topic to research"
                        },
                        "max_sources": {
                            "type": "integer",
                            "description": "Maximum number of sources to crawl (default 5)",
                            "default": 5
                        }
                    },
                    "required": ["topic"]
                }
            }
        ]
    
    async def create_content_brief(self, topic: str, content_type: str = "video") -> Dict[str, Any]:
        """
        High-level workflow: Create a comprehensive content brief for a topic.
        
        Args:
            topic: Topic to research
            content_type: Type of content (video, article, post)
            
        Returns:
            Dict with content brief
        """
        # Conduct research
        research_json = research_topic(topic, max_sources=5)
        research = json.loads(research_json)
        
        if "error" in research:
            return {"status": "error", "message": research["error"]}
        
        # Structure the brief based on content type
        brief = {
            "topic": topic,
            "content_type": content_type,
            "research_summary": research.get("summary", ""),
            "key_points": research.get("key_findings", []),
            "statistics": research.get("statistics", []),
            "sources": research.get("sources", []),
        }
        
        # Add content-specific sections
        if content_type == "video":
            brief["suggested_structure"] = self._generate_video_structure(research)
            brief["hook_ideas"] = self._generate_hooks(topic, research)
        elif content_type == "article":
            brief["suggested_outline"] = self._generate_article_outline(research)
        elif content_type == "post":
            brief["key_takeaways"] = research.get("key_findings", [])[:5]
        
        return {
            "status": "success",
            "brief": brief,
        }
    
    def _generate_video_structure(self, research: Dict) -> List[Dict[str, str]]:
        """Generate a suggested video structure from research."""
        structure = [
            {
                "section": "Hook",
                "duration": "0:00-0:30",
                "content": "Attention-grabbing opener with the main promise",
            },
            {
                "section": "Problem",
                "duration": "0:30-1:30",
                "content": "Define the problem or question being addressed",
            },
        ]
        
        # Add main points from research
        key_findings = research.get("key_findings", [])
        for i, finding in enumerate(key_findings[:5], 1):
            structure.append({
                "section": f"Point {i}",
                "duration": f"{i+1}:00-{i+2}:00",
                "content": finding[:100] if len(finding) > 100 else finding,
            })
        
        structure.extend([
            {
                "section": "Summary",
                "duration": "8:00-9:00",
                "content": "Recap key points and main takeaway",
            },
            {
                "section": "CTA",
                "duration": "9:00-9:30",
                "content": "Call to action (subscribe, comment, etc.)",
            },
        ])
        
        return structure
    
    def _generate_hooks(self, topic: str, research: Dict) -> List[str]:
        """Generate hook ideas for video intros."""
        stats = research.get("statistics", [])
        
        hooks = [
            f"Did you know that {stats[0][:50]}..." if stats else f"Most people get {topic} completely wrong...",
            f"I spent [X hours] researching {topic} so you don't have to.",
            f"The biggest mistake with {topic}? Let me show you...",
            f"After analyzing [X] sources on {topic}, here's what I found...",
        ]
        
        return hooks
    
    def _generate_article_outline(self, research: Dict) -> List[Dict[str, str]]:
        """Generate an article outline from research."""
        outline = [
            {"heading": "Introduction", "notes": "Hook + thesis statement"},
        ]
        
        for i, finding in enumerate(research.get("key_findings", [])[:5], 1):
            outline.append({
                "heading": f"Section {i}",
                "notes": finding[:100],
            })
        
        outline.append({"heading": "Conclusion", "notes": "Summary + call to action"})
        
        return outline
    
    async def quick_fact_check(self, claim: str) -> Dict[str, Any]:
        """
        Quick workflow: Search for sources to verify a claim.
        
        Args:
            claim: Claim to verify
            
        Returns:
            Dict with verification results
        """
        # Search for related information
        search_json = search_web(claim, num_results=5)
        search_results = json.loads(search_json)
        
        if "error" in search_results:
            return {"status": "error", "message": search_results["error"]}
        
        results = search_results.get("results", [])
        
        return {
            "status": "success",
            "claim": claim,
            "related_sources": results,
            "note": "Review these sources to verify the claim. Cross-reference multiple sources for accuracy.",
        }


def create_crawler_agent():
    """Factory function to create a configured ResearchCrawlerAgent."""
    return ResearchCrawlerAgent()
