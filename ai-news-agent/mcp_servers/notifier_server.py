from fastmcp import FastMCP
from typing import Dict, Any, Optional
import os
import requests
import asyncio
from telegram import Bot
from telegram.constants import ParseMode
import json

# Create the MCP Server
mcp = FastMCP("NotifierServer")

@mcp.tool()
async def send_telegram(message: str) -> Dict[str, Any]:
    """
    Send a message via Telegram bot.
    
    Args:
        message: The Markdown-formatted message string to send.
        
    Returns:
        Dictionary with success status and message_id or error text.
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not token or not chat_id:
        raise ValueError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")
        
    try:
        bot = Bot(token=token)
        
        # Basic chunking for Telegram's 4096 char limit
        max_length = 4000
        chunks = [message[i:i+max_length] for i in range(0, len(message), max_length)]
        
        message_ids = []
        for chunk in chunks:
            # Fallback to plain text if Markdown parsing fails (e.g. unescaped chars)
            try:
                result = await bot.send_message(
                    chat_id=chat_id,
                    text=chunk,
                    parse_mode=ParseMode.MARKDOWN
                )
            except Exception as e:
                print(f"Failed to send with Markdown, trying plain text. Error: {e}")
                result = await bot.send_message(
                    chat_id=chat_id,
                    text=chunk
                )
            message_ids.append(result.message_id)
            
        return {
            "success": True,
            "message_ids": message_ids
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@mcp.tool()
def send_gchat(message: str) -> Dict[str, Any]:
    """
    Send a message via Google Chat webhook.
    
    Args:
        message: The message string to send.
        
    Returns:
        Dictionary with success status and response code or error text.
    """
    webhook_url = os.getenv("GCHAT_WEBHOOK_URL")
    
    if not webhook_url:
        # Not raising ValueError here to allow graceful skip if GChat isn't configured
        return {
            "success": False,
            "error": "GCHAT_WEBHOOK_URL is not configured"
        }
        
    try:
        payload = {
            "text": message
        }
        
        response = requests.post(
            webhook_url,
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            return {
                "success": True,
                "status_code": response.status_code
            }
        else:
            return {
                "success": False,
                "error": f"HTTP {response.status_code}: {response.text}"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

if __name__ == "__main__":
    import dotenv
    dotenv.load_dotenv()
    mcp.run()
