import asyncio
import os
import argparse
from datetime import datetime
from typing import Dict, Any, Optional

from config import config
from agents.planning_agent import run_planning_agent
from agents.search_agent import run_search_agent
from agents.scraper_agent import run_scraper_agent
from agents.summarizer_agent import run_summarizer_agent
from agents.review_agent import run_review_agent

async def run_pipeline(dry_run: bool = False):
    """
    Executes the full AI News Agent E2E pipeline.
    
    1. Connect to MCP tool servers
    2. Planning Agent -> specifies queries
    3. Search Agent -> gets search results
    4. Scraper Agent -> gets article content
    5. Summarizer Agent -> drafts newsletter
    6. Review Agent -> grades draft (feedback loop)
    7. Notify -> sends via connected notifiers
    """
    start_time = datetime.now()
    today_str = start_time.strftime("%Y-%m-%d")
    print(f"[{start_time.isoformat()}] Starting AI News Pipeline...")
    
    # 1. Connect to MCP servers
    # In a real deployed setup, these would be separate processes/containers with HTTP/SSE endpoints.
    # For local execution, we mock the MCP Client connection to our local servers for simplicity in this demo.
    # In production with true MCP:
    # mcp_client = MultiServerMCPClient(servers={"search": "http://...", "scrape": "http://..."})
    # async with mcp_client as client:
    
    # Since fastmcp local mode in one process is tricky with multiple servers, 
    # we'll build a simple mock client that provides the tools directly from our modules
    # to demonstrate the architectural boundary.
    mcp_client = setup_mock_mcp_client()
    
    try:
        # 2. Planning Phase
        print(">> Phase 1: Planning")
        planning_input = {
            "date": today_str,
            "default_topics": config.default_topics,
            "max_queries": config.max_queries,
            "language": config.language,
            "timeframe": "7 days"
        }
        planning_output = await run_planning_agent(planning_input)
        
        queries_list = planning_output.get('queries', [])
        queries_text = "\n".join([f"• `{q['query']}`" for q in queries_list[:5]])
        planning_msg = f"🧠 **Planning Agent:** Đã tạo {len(queries_list)} truy vấn cho 7 ngày qua.\n\n**Keywords/Queries:**\n{queries_text}"
        
        print(f"   {planning_msg}")
        if not dry_run: await send_notifications(planning_msg, mcp_client)
        
        # 3. Search Phase
        print(">> Phase 2: Search")
        search_results = await run_search_agent(planning_output, mcp_client)
        
        # Extract unique sources/domains for logging
        from urllib.parse import urlparse
        domains = sorted(list(set(urlparse(r.get('link', '')).netloc for r in search_results if r.get('link'))))[:5]
        domains_text = ", ".join(domains) if domains else "None"
        
        search_msg = f"🔍 **Search Agent:** Tìm thấy {len(search_results)} kết quả.\nNguồn tin dự kiến: {domains_text}..."
        print(f"   {search_msg}")
        if not dry_run: await send_notifications(search_msg, mcp_client)
        
        # 4. Scrape Phase
        print(">> Phase 3: Scrape")
        scraped_content = await run_scraper_agent(planning_output, search_results, mcp_client)
        successes = len([s for s in scraped_content if s.get("success")])
        scrape_msg = f"🌐 **Scraper Agent:** Đã cào thành công {successes}/{len(scraped_content)} bài báo."
        print(f"   {scrape_msg}")
        if not dry_run: await send_notifications(scrape_msg, mcp_client)
        
        # 5. Summarize & 6. Review (with feedback loop)
        print(">> Phase 4 & 5: Summarize and Review")
        
        summarizer_input = {
            "search_results": search_results,
            "scraped_content": scraped_content,
            "language": config.language,
            "date": today_str
        }
        
        max_attempts = 3
        attempt = 1
        summary_draft = None
        is_approved = False
        feedback = ""
        
        while attempt <= max_attempts and not is_approved:
            print(f"   Attempt {attempt}/{max_attempts}...")
            
            # If we have feedback and it's a relevance issue, try searching again with better queries
            if attempt > 1 and ("không liên quan" in feedback.lower() or "lạc đề" in feedback.lower() or "filler" in feedback.lower()):
                print("   Relevance issue detected. Re-planning search with feedback...")
                planning_msg = f"🔄 **Re-planning:** Đang tạo lại truy vấn tìm kiếm dựa trên feedback: {feedback[:100]}..."
                if not dry_run: await send_notifications(planning_msg, mcp_client)
                
                # Re-run planning with feedback
                planning_output = await run_planning_agent({**planning_input, "feedback": feedback})
                
                # Log new queries
                queries_list = planning_output.get('queries', [])
                queries_text = "\n".join([f"• `{q['query']}`" for q in queries_list[:5]])
                planning_msg = f"🧠 **Planning Agent (Re-plan):** Đã cập nhật truy vấn.\n\n**New Queries:**\n{queries_text}"
                print(f"   {planning_msg}")
                if not dry_run: await send_notifications(planning_msg, mcp_client)
                
                # Re-run search
                search_results = await run_search_agent(planning_output, mcp_client)
                
                # Update summarizer input with new results
                summarizer_input["search_results"] = search_results
                
                # Re-run scrape
                scraped_content = await run_scraper_agent(planning_output, search_results, mcp_client)
                summarizer_input["scraped_content"] = scraped_content
                
            summary_draft = await run_summarizer_agent(summarizer_input, feedback)
            
            print("   Reviewing draft...")
            review_result = await run_review_agent(summary_draft)
            is_approved = review_result.get("approved", False)
            
            if is_approved:
                review_msg = f" ✅ **Review Agent:** Bản tin đã được DUYỆT (Điểm: {review_result.get('score')}/10)."
                print(f"   {review_msg}")
                if not dry_run: await send_notifications(review_msg, mcp_client)
            else:
                feedback = review_result.get("feedback", "No feedback provided")
                review_msg = f" ❌ **Review Agent:** Bản tin bị TỪ CHỐI (Điểm: {review_result.get('score')}/10).\nLý do: {feedback[:150]}..."
                print(f"   {review_msg}")
                if not dry_run: await send_notifications(review_msg, mcp_client)
                attempt += 1
                
        if not is_approved:
            print("   Max attempts reached. Proceeding with best effort draft.")
            
        # 7. Notify Phase
        print(">> Phase 6: Notify")
        if dry_run:
            print("\n" + "="*50)
            print("DRY RUN OUTPUT")
            print("="*50 + "\n")
            print(summary_draft.get("content", "No content generated"))
            print("\n" + "="*50)
            print("DRY RUN COMPLETE. No messages sent.")
        else:
            final_content = f"🗞 **BẢN TIN AI 7 NGÀY QUA** ({today_str})\n\n" + summary_draft.get("content", "")
            await send_notifications(final_content, mcp_client)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        print(f"[{end_time.isoformat()}] Pipeline finished in {duration:.2f} seconds.")
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        error_msg = f"🚨 **FATAL ERROR in pipeline:**\n```\n{str(e)}\n```"
        print(f"FATAL ERROR: {error_details}")
        if not dry_run: await send_notifications(error_msg, mcp_client)

async def send_notifications(message: str, mcp_client: Any):
    """Send the newsletter to configured channels using Notifier MCP tools."""
    if not message:
        print("No message to send.")
        return
        
    try:
        tools = await mcp_client.get_tools()
        telegram_tool = next((t for t in tools if t.name == "send_telegram"), None)
        gchat_tool = next((t for t in tools if t.name == "send_gchat"), None)
        
        if telegram_tool and config.telegram_bot_token:
            print("   Sending to Telegram...")
            res = await telegram_tool.ainvoke({"message": message})
            print(f"   Telegram result: {res}")
            
        if gchat_tool and config.gchat_webhook_url:
            print("   Sending to Google Chat...")
            res = await gchat_tool.ainvoke({"message": message})
            print(f"   GChat result: {res}")
    except Exception as e:
        print(f"Error sending notifications: {e}")

def setup_mock_mcp_client():
    """
    Sets up a mock MCP client that exposes tools from our server modules.
    This simulates the MultiServerMCPClient connection locally without managing
    multiple sub-processes in this demo.
    """
    class MockTool:
        def __init__(self, name, func, is_async=False):
            self.name = name
            self.func = func
            self.is_async = is_async
            
        async def ainvoke(self, args):
            if self.is_async:
                return await self.func(**args)
            return self.func(**args)
            
    class MockClient:
        async def get_tools(self):
            # Import tool functions from our server modules
            from mcp_servers.search_server import search_google, search_news
            from mcp_servers.scraper_server import scrape_url, extract_article
            from mcp_servers.notifier_server import send_telegram, send_gchat
            
            return [
                MockTool("search_google", search_google),
                MockTool("search_news", search_news),
                MockTool("scrape_url", scrape_url),
                MockTool("extract_article", extract_article),
                MockTool("send_telegram", send_telegram, is_async=True),
                MockTool("send_gchat", send_gchat)
            ]
            
    return MockClient()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI News Agent Pipeline")
    parser.add_argument("--dry-run", action="store_true", help="Run pipeline but don't send notifications")
    args = parser.parse_args()
    
    try:
        config.validate_keys()
        asyncio.run(run_pipeline(dry_run=args.dry_run))
    except ValueError as e:
        print(f"Configuration Error: {e}")
        print("Please check your .env file.")
        exit(1)
