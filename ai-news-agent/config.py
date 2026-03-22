import os
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class AppConfig(BaseModel):
    """Application configuration and environment variables."""
    # API Keys
    gemini_api_key: str = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    serpapi_api_key: str = Field(default_factory=lambda: os.getenv("SERPAPI_API_KEY", ""))
    telegram_bot_token: str = Field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    telegram_chat_id: str = Field(default_factory=lambda: os.getenv("TELEGRAM_CHAT_ID", ""))
    gchat_webhook_url: str = Field(default_factory=lambda: os.getenv("GCHAT_WEBHOOK_URL", ""))

    # App Settings
    model_name: str = Field(default_factory=lambda: os.getenv("MODEL_NAME", "gemini-2.0-flash-lite"))
    schedule_time: str = Field(default_factory=lambda: os.getenv("SCHEDULE_TIME", "08:00"))
    timezone: str = Field(default_factory=lambda: os.getenv("TIMEZONE", "Asia/Ho_Chi_Minh"))
    language: str = Field(default_factory=lambda: os.getenv("LANGUAGE", "vi"))
    max_queries: int = Field(default_factory=lambda: int(os.getenv("MAX_QUERIES", "5")))

    # Default Topics for daily search (Focused on AI Papers as requested)
    default_topics: list[str] = [
        "AI research papers",
        "Large Language Models breakthrough",
        "Machine Learning ArXiv papers",
        "AI safety and alignment research",
        "Generative AI technical news"
    ]

    def validate_keys(self):
        """Check if required API keys are present."""
        missing = []
        if not self.gemini_api_key:
            missing.append("GEMINI_API_KEY")
        if not self.serpapi_api_key:
            missing.append("SERPAPI_API_KEY")
            
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
            
        # At least one notifier should be configured
        if not self.telegram_bot_token and not self.gchat_webhook_url:
            print("Warning: Neither Telegram nor Google Chat is configured. Notifications will fail.")

# Global instance
config = AppConfig()
