from typing import Dict, Any, List
import asyncio

async def run_scraper_agent(planning_output: Dict[str, Any], search_results: List[Dict[str, Any]], mcp_client: Any) -> List[Dict[str, Any]]:
    """
    Scraper Agent extracts content from URLs provided by Planning and Search agents
    using the MCP Scraper Server.
    
    Args:
        planning_output: Output from the Planning Agent containing specific URLs to scrape.
        search_results: Results from the Search Agent containing links.
        mcp_client: MultiServerMCPClient instance connected to tool servers.
        
    Returns:
        List of dictionaries with scraped content and metadata.
    """
    # 1. Gather all URLs to scrape and deduplicate
    planning_urls = planning_output.get("urls_to_scrape", [])
    search_urls = [r.get("link") for r in search_results if r.get("link")]
    
    all_urls = list(set(planning_urls + search_urls))
    if not all_urls:
        return []

    try:
        tools = await mcp_client.get_tools()
        scrape_tool = next((t for t in tools if t.name == "scrape_url"), None)
        
        if not scrape_tool:
            print("Warning: scrape_url tool not found in MCP servers")
            return []
            
        scraped_content = []
        
        # For a robust scraper, we should limit concurrency and handle rate limiting
        # Here we do it essentially sequentially for simplicity and safety against bans
        for url in all_urls:
            try:
                # Invoke the tool
                result = await scrape_tool.ainvoke({"url": url})
                
                if isinstance(result, dict):
                    scraped_content.append(result)
                else:
                    # Parse if return type is mocked/wrapped as string
                    import json
                    try:
                        parsed = json.loads(result) if isinstance(result, str) else result
                        if isinstance(parsed, dict):
                            scraped_content.append(parsed)
                    except:
                        pass
            except Exception as e:
                print(f"Error scraping '{url}': {e}")
                # Record failure but keep pipeline moving
                scraped_content.append({
                    "url": url,
                    "title": None,
                    "content": None,
                    "success": False,
                    "error": str(e)
                })
                
        return scraped_content
    except Exception as e:
        print(f"Scraper Agent encountered a major error: {e}")
        return []
