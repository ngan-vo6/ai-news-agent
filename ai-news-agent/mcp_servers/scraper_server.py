from fastmcp import FastMCP
from typing import Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# Create the MCP Server
mcp = FastMCP("ScraperServer")

def _fetch_with_timeout(url: str, timeout: int = 10) -> requests.Response:
    """Fetch URL with timeout and standard headers."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    return requests.get(url, headers=headers, timeout=timeout)

def _extract_text_from_html(html: str) -> str:
    """Extract clean text from HTML."""
    soup = BeautifulSoup(html, "html.parser")
    
    # Remove script and style elements
    for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
        script.extract()
        
    # Get text
    text = soup.get_text(separator="\n", strip=True)
    
    # Simple cleanup of multiple newlines
    lines = (line.strip() for line in text.splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    text = '\n'.join(chunk for chunk in chunks if chunk)
    
    return text

@mcp.tool()
def scrape_url(url: str) -> Dict[str, Any]:
    """
    Scrape content from a given URL and extract clean text.
    
    Args:
        url: The HTTP(S) URL to scrape.
        
    Returns:
        Dictionary containing url, title, extracted content, success flag, and error message if any.
    """
    if not url.startswith("http"):
        return {
            "url": url,
            "title": None,
            "content": None,
            "scraped_at": datetime.now().isoformat(),
            "success": False,
            "error": "Invalid URL"
        }
        
    try:
        response = _fetch_with_timeout(url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, "html.parser")
        title = soup.title.string if soup.title else "No Title"
        content = _extract_text_from_html(response.content)
        
        # Truncate content if it's exceedingly long
        if len(content) > 50000:
            content = content[:50000] + "\n...[truncated]"
            
        return {
            "url": url,
            "title": title.strip(),
            "content": content,
            "scraped_at": datetime.now().isoformat(),
            "success": True
        }
    except requests.exceptions.Timeout:
        return {
            "url": url,
            "title": None,
            "content": None,
            "scraped_at": datetime.now().isoformat(),
            "success": False,
            "error": "Timeout after 10s"
        }
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response else "Unknown"
        return {
            "url": url,
            "title": None,
            "content": None,
            "scraped_at": datetime.now().isoformat(),
            "success": False,
            "error": f"HTTP {status}"
        }
    except Exception as e:
        return {
            "url": url,
            "title": None,
            "content": None,
            "scraped_at": datetime.now().isoformat(),
            "success": False,
            "error": str(e)
        }

@mcp.tool()
def extract_article(url: str) -> Dict[str, Any]:
    """
    Extract specifically article content from a web page (similar to scrape_url but focused).
    
    Args:
        url: The URL of the news article.
        
    Returns:
        Dictionary containing extracted article details.
    """
    # For now, behaves the same as scrape_url but in a real system might use specialized 
    # extractors like newspaper3k or readability
    return scrape_url(url)

if __name__ == "__main__":
    mcp.run()
