from fastmcp import FastMCP
from typing import List, Dict, Any, Optional
from langchain_community.utilities import SerpAPIWrapper
from datetime import datetime, timedelta
import os

# Create the MCP Server
mcp = FastMCP("SearchServer")

def get_serpapi_wrapper() -> SerpAPIWrapper:
    """Helper to initialize SerpAPI wrapper with key validation."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        raise ValueError("SERPAPI_API_KEY environment variable is not set")
    return SerpAPIWrapper(serpapi_api_key=api_key)

@mcp.tool()
def search_google(query: str, num_results: int = 5) -> List[Dict[str, Any]]:
    """
    Search Google for general queries and return structured results.
    
    Args:
        query: The search term to look for on Google.
        num_results: Max number of results to return (default: 5, max: 20).
    
    Returns:
        List of dictionaries containing title, snippet, link, source, and date.
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")
        
    num_results = min(max(1, num_results), 20)
    
    try:
        search = get_serpapi_wrapper()
        # SerpAPI returns a string representation, so we parse it manually
        # In a real implementation we would use the raw JSON response
        params = {
            "q": query,
            "num": num_results,
            "engine": "google"
        }
        print(f"SERPAPI SEARCH: {params}")
        res = search.results(params)
        raw_results = res.get("organic_results", [])
        
        parsed_results = []
        # Common junk domains to filter out if not explicitly requested
        junk_domains = ["spotify.com", "instagram.com", "facebook.com", "youtube.com", "wikipedia.org", "linkedin.com"]
        
        for r in raw_results[:num_results]:
            link = r.get("link", "")
            # If the query had "site:", we should be strict
            is_site_restricted = "site:" in query.lower()
            domain_match = any(d in link for d in ["techcrunch", "theverge", "venturebeat", "wired", "arxiv", "openai", "deepmind", "anthropic", "meta"])
            
            if is_site_restricted and not domain_match:
                # Still check if it's one of the explicitly excluded junk ones
                if any(jd in link for jd in junk_domains):
                    continue
            
            parsed_results.append({
                "title": r.get("title", "No title"),
                "snippet": r.get("snippet", "No snippet"),
                "link": link,
                "source": r.get("source", "Unknown"),
                "date": r.get("date", datetime.now().strftime("%Y-%m-%d"))
            })
            
        print(f"   Found {len(parsed_results)} valid results after filtering junk.")
        return parsed_results
    except Exception as e:
        print(f"Error executing Google search: {e}")
        return []

@mcp.tool()
def search_news(topic: str, days_back: int = 1) -> List[Dict[str, Any]]:
    """
    Search Google News specifically for a topic from the recent past.
    
    Args:
        topic: The news topic to search for.
        days_back: Number of days to search back (default: 1).
        
    Returns:
        List of dictionaries containing title, snippet, link, source, and date.
    """
    if not topic or not topic.strip():
        raise ValueError("Topic cannot be empty")
        
    try:
        search = get_serpapi_wrapper()
        tbs_param = f"qdr:d{days_back}" if days_back > 0 else "qdr:w"
        
        params = {
            "q": topic,
            "tbm": "nws", # News search
            "tbs": tbs_param, # Time filter
            "num": 10,
            "engine": "google"
        }
        
        res = search.results(params)
        raw_results = res.get("news_results", [])
        
        parsed_results = []
        for r in raw_results:
            parsed_results.append({
                "title": r.get("title", "No title"),
                "snippet": r.get("snippet", r.get("source", "No snippet")),
                "link": r.get("link", ""),
                "source": r.get("source", "Unknown"),
                "date": r.get("date", datetime.now().strftime("%Y-%m-%d"))
            })
            
        return parsed_results
    except Exception as e:
        print(f"Error executing News search: {e}")
        return []

if __name__ == "__main__":
    import dotenv
    dotenv.load_dotenv()
    mcp.run()
