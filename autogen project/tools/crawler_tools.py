"""
Web crawler and research tools for autonomous content research.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import json
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

import sys
sys.path.append('..')
from config.settings import get_settings


@dataclass
class SearchResult:
    """Data class representing a search result."""
    title: str
    url: str
    snippet: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
        }


@dataclass
class CrawledPage:
    """Data class representing a crawled web page."""
    url: str
    title: str
    main_content: str
    headings: List[str]
    key_points: List[str]
    word_count: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "title": self.title,
            "main_content": self.main_content[:2000] + "..." if len(self.main_content) > 2000 else self.main_content,
            "headings": self.headings[:10],
            "key_points": self.key_points[:10],
            "word_count": self.word_count,
        }


@dataclass
class ResearchBrief:
    """Data class representing a compiled research brief."""
    topic: str
    summary: str
    key_findings: List[str]
    sources: List[Dict[str, str]]
    statistics: List[str]
    quotes: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "summary": self.summary,
            "key_findings": self.key_findings,
            "sources": self.sources,
            "statistics": self.statistics,
            "quotes": self.quotes,
        }


class CrawlerTools:
    """
    Tools for web crawling and research.
    Supports searching the web and extracting content from pages.
    """
    
    # Headers to mimic a browser
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    
    def __init__(self, serp_api_key: Optional[str] = None):
        settings = get_settings()
        self.serp_api_key = serp_api_key or settings.crawler.serp_api_key
        self.timeout = settings.crawler.timeout
        self.max_results = settings.crawler.max_results
    
    def search_web(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """
        Search the web for a query.
        Uses SerpAPI if available, otherwise falls back to DuckDuckGo.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            List of SearchResult objects
        """
        if self.serp_api_key:
            return self._search_serpapi(query, num_results)
        else:
            return self._search_duckduckgo(query, num_results)
    
    def _search_serpapi(self, query: str, num_results: int) -> List[SearchResult]:
        """Search using SerpAPI (Google results)."""
        try:
            url = "https://serpapi.com/search"
            params = {
                "q": query,
                "api_key": self.serp_api_key,
                "num": num_results,
                "engine": "google",
            }
            
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            results = []
            for item in data.get("organic_results", [])[:num_results]:
                results.append(SearchResult(
                    title=item.get("title", ""),
                    url=item.get("link", ""),
                    snippet=item.get("snippet", ""),
                ))
            
            return results
            
        except Exception as e:
            print(f"SerpAPI error: {e}")
            return []
    
    def _search_duckduckgo(self, query: str, num_results: int) -> List[SearchResult]:
        """Fallback search using DuckDuckGo HTML (no API key needed)."""
        try:
            url = "https://html.duckduckgo.com/html/"
            params = {"q": query}
            
            response = requests.post(url, data=params, headers=self.HEADERS, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []
            
            for result in soup.select(".result")[:num_results]:
                title_elem = result.select_one(".result__title a")
                snippet_elem = result.select_one(".result__snippet")
                
                if title_elem:
                    results.append(SearchResult(
                        title=title_elem.get_text(strip=True),
                        url=title_elem.get("href", ""),
                        snippet=snippet_elem.get_text(strip=True) if snippet_elem else "",
                    ))
            
            return results
            
        except Exception as e:
            print(f"DuckDuckGo search error: {e}")
            return []
    
    def crawl_page(self, url: str) -> Optional[CrawledPage]:
        """
        Crawl a single web page and extract content.
        
        Args:
            url: URL to crawl
            
        Returns:
            CrawledPage object or None if failed
        """
        try:
            response = requests.get(url, headers=self.HEADERS, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Get title
            title = soup.title.string if soup.title else ""
            
            # Get headings
            headings = []
            for tag in ["h1", "h2", "h3"]:
                for heading in soup.find_all(tag)[:10]:
                    text = heading.get_text(strip=True)
                    if text:
                        headings.append(text)
            
            # Get main content
            main_content = ""
            
            # Try to find main content area
            main_selectors = ["article", "main", ".content", ".post-content", "#content"]
            for selector in main_selectors:
                main_elem = soup.select_one(selector)
                if main_elem:
                    main_content = main_elem.get_text(separator="\n", strip=True)
                    break
            
            # Fallback to body
            if not main_content:
                body = soup.find("body")
                if body:
                    main_content = body.get_text(separator="\n", strip=True)
            
            # Clean up content
            main_content = re.sub(r'\n\s*\n', '\n\n', main_content)
            main_content = main_content[:10000]  # Limit size
            
            # Extract key points (sentences with key indicators)
            key_points = self._extract_key_points(main_content)
            
            # Word count
            word_count = len(main_content.split())
            
            return CrawledPage(
                url=url,
                title=title,
                main_content=main_content,
                headings=headings,
                key_points=key_points,
                word_count=word_count,
            )
            
        except Exception as e:
            print(f"Crawl error for {url}: {e}")
            return None
    
    def _extract_key_points(self, text: str) -> List[str]:
        """Extract key points from text based on patterns."""
        key_points = []
        
        # Split into sentences
        sentences = re.split(r'[.!?]\s+', text)
        
        # Key indicators
        indicators = [
            "important", "key", "essential", "crucial", "significant",
            "research shows", "studies show", "according to", "percent",
            "million", "billion", "first", "best", "top", "most",
        ]
        
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 30 and len(sentence) < 300:
                if any(ind in sentence.lower() for ind in indicators):
                    key_points.append(sentence)
        
        return key_points[:15]
    
    def research_topic(self, topic: str, max_sources: int = 5) -> ResearchBrief:
        """
        Conduct research on a topic by searching and crawling relevant pages.
        
        Args:
            topic: Topic to research
            max_sources: Maximum number of sources to crawl
            
        Returns:
            ResearchBrief object with compiled findings
        """
        # Search for relevant pages
        search_results = self.search_web(topic, num_results=max_sources * 2)
        
        # Crawl top results
        crawled_pages = []
        for result in search_results[:max_sources]:
            page = self.crawl_page(result.url)
            if page:
                crawled_pages.append(page)
        
        # Compile findings
        all_key_points = []
        sources = []
        statistics = []
        
        for page in crawled_pages:
            sources.append({
                "title": page.title,
                "url": page.url,
            })
            all_key_points.extend(page.key_points)
            
            # Extract statistics
            stat_pattern = r'\d+(?:\.\d+)?(?:\s*(?:percent|%|million|billion|thousand))'
            for match in re.finditer(stat_pattern, page.main_content, re.IGNORECASE):
                # Get context around the stat
                start = max(0, match.start() - 50)
                end = min(len(page.main_content), match.end() + 100)
                context = page.main_content[start:end].strip()
                if context not in statistics:
                    statistics.append(context)
        
        # Deduplicate key points
        unique_points = list(dict.fromkeys(all_key_points))[:15]
        
        # Generate summary (basic - LLM will improve this)
        summary = f"Research on '{topic}' compiled from {len(sources)} sources. "
        summary += f"Found {len(unique_points)} key points and {len(statistics)} statistics."
        
        return ResearchBrief(
            topic=topic,
            summary=summary,
            key_findings=unique_points,
            sources=sources,
            statistics=statistics[:10],
            quotes=[],  # LLM agent will extract meaningful quotes
        )


# Tool functions for AutoGen agents
def search_web(query: str, num_results: int = 10) -> str:
    """
    Search the web for a query.
    Returns JSON with search results.
    """
    tools = CrawlerTools()
    try:
        results = tools.search_web(query, num_results)
        return json.dumps({
            "query": query,
            "results_count": len(results),
            "results": [r.to_dict() for r in results],
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def crawl_webpage(url: str) -> str:
    """
    Crawl a web page and extract its content.
    Returns JSON with page content, headings, and key points.
    """
    tools = CrawlerTools()
    try:
        page = tools.crawl_page(url)
        if page:
            return json.dumps(page.to_dict(), indent=2)
        return json.dumps({"error": "Failed to crawl page"})
    except Exception as e:
        return json.dumps({"error": str(e)})


def research_topic(topic: str, max_sources: int = 5) -> str:
    """
    Conduct research on a topic by searching and crawling relevant pages.
    Returns JSON with a research brief including key findings and sources.
    """
    tools = CrawlerTools()
    try:
        brief = tools.research_topic(topic, max_sources)
        return json.dumps(brief.to_dict(), indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})
