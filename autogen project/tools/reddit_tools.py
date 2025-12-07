"""
Reddit API (PRAW) tools for finding content ideas from subreddits.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import json

try:
    import praw
    PRAW_AVAILABLE = True
except ImportError:
    PRAW_AVAILABLE = False

import sys
sys.path.append('..')
from config.settings import get_settings


@dataclass
class RedditPost:
    """Data class representing a Reddit post."""
    post_id: str
    title: str
    selftext: str
    subreddit: str
    score: int
    num_comments: int
    url: str
    created_utc: float
    top_comments: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "post_id": self.post_id,
            "title": self.title,
            "selftext": self.selftext[:500] + "..." if len(self.selftext) > 500 else self.selftext,
            "subreddit": self.subreddit,
            "score": self.score,
            "num_comments": self.num_comments,
            "url": self.url,
            "created_utc": self.created_utc,
            "top_comments": self.top_comments[:5],
        }


@dataclass
class ContentIdea:
    """Data class representing a content idea derived from Reddit."""
    title: str
    angle: str
    key_points: List[str]
    source_url: str
    source_subreddit: str
    engagement_score: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "angle": self.angle,
            "key_points": self.key_points,
            "source_url": self.source_url,
            "source_subreddit": self.source_subreddit,
            "engagement_score": self.engagement_score,
        }


class RedditTools:
    """
    Tools for finding content ideas from Reddit using PRAW.
    Scans subreddits for high-engagement posts and extracts ideas.
    """
    
    # Default subreddits for content creators
    DEFAULT_SUBREDDITS = [
        "YouTube",
        "NewTubers",
        "youtubers",
        "ContentCreator",
        "Entrepreneur",
        "SideProject",
        "artificial",
        "MachineLearning",
        "technology",
    ]
    
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        settings = get_settings()
        self.client_id = client_id or settings.reddit.client_id
        self.client_secret = client_secret or settings.reddit.client_secret
        self.user_agent = user_agent or settings.reddit.user_agent
        self._reddit = None
    
    @property
    def reddit(self) -> 'praw.Reddit':
        """Lazy initialization of Reddit client."""
        if self._reddit is None:
            if not PRAW_AVAILABLE:
                raise ImportError("praw is required. Install with: pip install praw")
            
            self._reddit = praw.Reddit(
                client_id=self.client_id,
                client_secret=self.client_secret,
                user_agent=self.user_agent,
            )
        return self._reddit
    
    def search_subreddit(
        self,
        subreddit_name: str,
        query: str = "",
        time_filter: str = "month",
        limit: int = 25,
        min_score: int = 10,
        min_comments: int = 5,
    ) -> List[RedditPost]:
        """
        Search a subreddit for relevant posts.
        
        Args:
            subreddit_name: Name of the subreddit
            query: Search query (optional, if empty gets top posts)
            time_filter: Time filter (hour, day, week, month, year, all)
            limit: Maximum posts to fetch
            min_score: Minimum upvotes required
            min_comments: Minimum comments required
            
        Returns:
            List of RedditPost objects
        """
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            
            if query:
                posts = subreddit.search(query, time_filter=time_filter, limit=limit)
            else:
                posts = subreddit.top(time_filter=time_filter, limit=limit)
            
            results = []
            for post in posts:
                if post.score >= min_score and post.num_comments >= min_comments:
                    # Get top comments
                    post.comments.replace_more(limit=0)
                    top_comments = [
                        comment.body[:200] for comment in post.comments[:5]
                        if hasattr(comment, 'body') and len(comment.body) > 20
                    ]
                    
                    results.append(RedditPost(
                        post_id=post.id,
                        title=post.title,
                        selftext=post.selftext or "",
                        subreddit=subreddit_name,
                        score=post.score,
                        num_comments=post.num_comments,
                        url=f"https://reddit.com{post.permalink}",
                        created_utc=post.created_utc,
                        top_comments=top_comments,
                    ))
            
            return results
            
        except Exception as e:
            print(f"Reddit API error: {e}")
            return []
    
    def find_content_ideas(
        self,
        topic: str,
        subreddits: List[str] = None,
        max_ideas: int = 15,
    ) -> List[ContentIdea]:
        """
        Find content ideas related to a topic from multiple subreddits.
        
        Args:
            topic: Topic to search for
            subreddits: List of subreddits to search (defaults to preset list)
            max_ideas: Maximum number of ideas to return
            
        Returns:
            List of ContentIdea objects
        """
        subreddits = subreddits or self.DEFAULT_SUBREDDITS
        all_posts = []
        
        # Search each subreddit
        for sub in subreddits:
            try:
                posts = self.search_subreddit(sub, query=topic, limit=10)
                all_posts.extend(posts)
            except Exception as e:
                print(f"Error searching r/{sub}: {e}")
                continue
        
        # Sort by engagement (score + comments)
        all_posts.sort(key=lambda p: p.score + p.num_comments, reverse=True)
        
        # Convert to content ideas
        ideas = []
        for post in all_posts[:max_ideas]:
            idea = self._post_to_idea(post)
            if idea:
                ideas.append(idea)
        
        return ideas
    
    def _post_to_idea(self, post: RedditPost) -> Optional[ContentIdea]:
        """
        Convert a Reddit post into a content idea.
        
        This is a simple extraction; the LLM agent will improve these.
        """
        # Extract key points from title and top comments
        key_points = []
        
        # Add main question/topic from title
        title = post.title
        if "?" in title:
            key_points.append(f"Address: {title}")
        
        # Extract insights from top comments
        for comment in post.top_comments[:3]:
            if len(comment) > 50:
                key_points.append(f"Cover: {comment[:100]}...")
        
        # Generate a suggested video title
        suggested_title = self._generate_title_suggestion(post.title)
        
        # Determine angle
        angle = "Tutorial/How-to"
        if "?" in title:
            angle = "Q&A / Explainer"
        elif any(word in title.lower() for word in ["best", "top", "vs", "comparison"]):
            angle = "Comparison / Listicle"
        elif any(word in title.lower() for word in ["story", "experience", "journey"]):
            angle = "Story / Case Study"
        
        return ContentIdea(
            title=suggested_title,
            angle=angle,
            key_points=key_points,
            source_url=post.url,
            source_subreddit=post.subreddit,
            engagement_score=post.score + post.num_comments,
        )
    
    def _generate_title_suggestion(self, reddit_title: str) -> str:
        """Generate a YouTube-style title from a Reddit post title."""
        # Clean up the title
        title = reddit_title.strip()
        
        # Remove common Reddit prefixes
        prefixes_to_remove = ["[Question]", "[Help]", "[Discussion]", "ELI5:", "CMV:"]
        for prefix in prefixes_to_remove:
            title = title.replace(prefix, "").strip()
        
        # Convert question to statement if needed
        if title.endswith("?"):
            title = title[:-1]
            title = f"How to {title.lower()}" if not title.lower().startswith(("how", "what", "why", "when")) else title
        
        return title[:100]
    
    def get_trending_topics(self, subreddits: List[str] = None) -> List[Dict[str, Any]]:
        """
        Get trending topics from specified subreddits.
        
        Args:
            subreddits: List of subreddits to check
            
        Returns:
            List of trending topics with engagement stats
        """
        subreddits = subreddits or self.DEFAULT_SUBREDDITS[:5]
        trending = []
        
        for sub_name in subreddits:
            try:
                subreddit = self.reddit.subreddit(sub_name)
                for post in subreddit.hot(limit=5):
                    if post.score > 50:
                        trending.append({
                            "title": post.title,
                            "subreddit": sub_name,
                            "score": post.score,
                            "comments": post.num_comments,
                            "url": f"https://reddit.com{post.permalink}",
                        })
            except Exception:
                continue
        
        # Sort by engagement
        trending.sort(key=lambda x: x["score"], reverse=True)
        return trending[:20]


# Tool functions for AutoGen agents
def find_reddit_content_ideas(topic: str, max_ideas: int = 15) -> str:
    """
    Find content ideas from Reddit for a given topic.
    Returns JSON with content ideas including titles, angles, and key points.
    """
    tools = RedditTools()
    try:
        ideas = tools.find_content_ideas(topic, max_ideas=max_ideas)
        return json.dumps({
            "topic": topic,
            "ideas_count": len(ideas),
            "ideas": [idea.to_dict() for idea in ideas],
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def search_subreddit(subreddit: str, query: str = "", limit: int = 10) -> str:
    """
    Search a specific subreddit for posts.
    Returns JSON with matching posts.
    """
    tools = RedditTools()
    try:
        posts = tools.search_subreddit(subreddit, query=query, limit=limit)
        return json.dumps({
            "subreddit": subreddit,
            "query": query,
            "posts_count": len(posts),
            "posts": [post.to_dict() for post in posts],
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def get_reddit_trending(subreddits: str = "") -> str:
    """
    Get trending topics from subreddits.
    subreddits: comma-separated list of subreddit names (optional)
    Returns JSON with trending posts.
    """
    tools = RedditTools()
    try:
        subs = [s.strip() for s in subreddits.split(",") if s.strip()] if subreddits else None
        trending = tools.get_trending_topics(subs)
        return json.dumps({
            "trending_count": len(trending),
            "trending": trending,
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})
