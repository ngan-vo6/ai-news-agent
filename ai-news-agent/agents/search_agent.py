from typing import Dict, Any, List
import asyncio

async def run_search_agent(planning_output: Dict[str, Any], mcp_client: Any) -> List[Dict[str, Any]]:
    """
    Search Agent executes queries provided by the Planning Agent using the MCP Search Server.
    
    Args:
        planning_output: Output from the Planning Agent containing queries.
        mcp_client: MultiServerMCPClient instance connected to tool servers.
        
    Returns:
        List of deduplicated search results.
    """
    queries = planning_output.get("queries", [])
    if not queries:
        return []
        
    # Get tools from MCP client
    # Assuming mcp_client exposes tools as standard LangChain tools
    try:
        tools = await mcp_client.get_tools()
        
        # Find the tools
        search_google_tool = next((t for t in tools if t.name == "search_google"), None)
        search_news_tool = next((t for t in tools if t.name == "search_news"), None)
        
        if not search_google_tool:
            print("Warning: search_google tool not found in MCP servers")
            return []
            
        all_results = []
        
        for q in queries:
            try:
                query_str = q["query"]
                # Decide which tool to use
                # Default to search_google as it's more flexible with site operators
                selected_tool = search_google_tool
                
                # If it's a general non-site-specific news query, use search_news
                if "site:" not in query_str.lower() and ("news" in query_str.lower() or "latest" in query_str.lower()):
                    if search_news_tool:
                        selected_tool = search_news_tool
                
                result_str = await selected_tool.ainvoke({
                    "query": query_str, 
                    "num_results": q["max_results"]
                })
                
                # The tool returns a list of dicts directly from FastMCP
                if isinstance(result_str, list):
                    all_results.extend(result_str)
                else:
                    # If it returns string (LangChain tool wrapper behavior), try to parse
                    import json
                    # Depending on how langchain-mcp-adapters wraps it, it might be stringified
                    try:
                        parsed = json.loads(result_str) if isinstance(result_str, str) else result_str
                        if isinstance(parsed, list):
                            all_results.extend(parsed)
                    except:
                        print(f"Failed to parse tool result: {str(result_str)[:100]}...")
            except Exception as e:
                print(f"Error executing query '{q['query']}': {e}")
                
        # Deduplicate by link
        seen_links = set()
        unique_results = []
        for res in all_results:
            link = res.get("link")
            if link and link not in seen_links:
                seen_links.add(link)
                unique_results.append(res)
                
        return unique_results
    except Exception as e:
        print(f"Search Agent encountered a major error: {e}")
        return []
