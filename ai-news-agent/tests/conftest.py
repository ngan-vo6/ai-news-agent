"""
Shared fixtures & mock data for AI News Agent test suite.

Provides mock objects for all agents, MCP servers, and sample data
that flows through the pipeline:
  Scheduler → Planning → Search/Scrape → Summarize → Review → Notify
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, date


# ─────────────────────────────────────────────
# 📌 Sample Data: mirrors real agent I/O schemas
# ─────────────────────────────────────────────

@pytest.fixture
def sample_date():
    """Current date context passed to Planning Agent."""
    return "2026-03-22"


@pytest.fixture
def sample_planning_input(sample_date):
    """Input to Planning Agent from Scheduler."""
    return {
        "date": sample_date,
        "default_topics": ["AI", "Machine Learning", "LLM", "Computer Vision", "AI Safety"],
        "max_queries": 5,
        "language": "vi",
    }


@pytest.fixture
def sample_planning_output():
    """Output of Planning Agent → input for Search & Scraper Agents."""
    return {
        "queries": [
            {"query": "latest AI breakthroughs March 2026", "priority": "high", "max_results": 5},
            {"query": "GPT-5 news today", "priority": "high", "max_results": 5},
            {"query": "AI regulation 2026", "priority": "medium", "max_results": 3},
            {"query": "computer vision research papers 2026", "priority": "medium", "max_results": 3},
            {"query": "AI safety alignment news", "priority": "low", "max_results": 2},
        ],
        "focus_areas": ["LLM", "AI Safety", "Computer Vision"],
        "urls_to_scrape": [
            "https://arxiv.org/list/cs.AI/recent",
            "https://blog.google/technology/ai/",
        ],
    }


@pytest.fixture
def sample_search_results():
    """Output of Search Agent → partial input for Summarizer Agent."""
    return [
        {
            "title": "GPT-5 Released with Multimodal Reasoning",
            "snippet": "OpenAI announces GPT-5 with advanced reasoning...",
            "link": "https://openai.com/blog/gpt5",
            "source": "openai.com",
            "date": "2026-03-21",
        },
        {
            "title": "DeepMind Achieves Breakthrough in Protein Folding",
            "snippet": "New AlphaFold model predicts protein interactions...",
            "link": "https://deepmind.google/research/alphafold3",
            "source": "deepmind.google",
            "date": "2026-03-20",
        },
        {
            "title": "EU AI Act Enforcement Begins",
            "snippet": "European Union starts enforcing comprehensive AI regulation...",
            "link": "https://ec.europa.eu/ai-act",
            "source": "ec.europa.eu",
            "date": "2026-03-22",
        },
    ]


@pytest.fixture
def sample_scraped_content():
    """Output of Scraper Agent → partial input for Summarizer Agent."""
    return [
        {
            "url": "https://openai.com/blog/gpt5",
            "title": "GPT-5 Released with Multimodal Reasoning",
            "content": "OpenAI has released GPT-5, featuring advanced multimodal reasoning, "
                       "improved code generation, and a 1M token context window. The model "
                       "shows significant improvements in mathematical reasoning and scientific analysis.",
            "scraped_at": "2026-03-22T08:00:00",
            "success": True,
        },
        {
            "url": "https://deepmind.google/research/alphafold3",
            "title": "DeepMind AlphaFold 3",
            "content": "DeepMind's AlphaFold 3 can now predict protein-protein interactions "
                       "with 95% accuracy, opening new doors for drug discovery.",
            "scraped_at": "2026-03-22T08:01:00",
            "success": True,
        },
        {
            "url": "https://example.com/broken-page",
            "title": None,
            "content": None,
            "scraped_at": "2026-03-22T08:02:00",
            "success": False,
            "error": "Timeout after 10s",
        },
    ]


@pytest.fixture
def sample_summarizer_input(sample_search_results, sample_scraped_content):
    """Combined input for Summarizer Agent (search + scrape results)."""
    return {
        "search_results": sample_search_results,
        "scraped_content": sample_scraped_content,
        "language": "vi",
        "date": "2026-03-22",
    }


@pytest.fixture
def sample_summary_draft():
    """Output of Summarizer Agent → input for Review Agent."""
    return {
        "title": "📰 Bản Tin AI - 22/03/2026",
        "content": (
            "# 📰 Bản Tin AI Hàng Ngày - 22/03/2026\n\n"
            "## 1. 🚀 GPT-5 Ra Mắt Với Khả Năng Suy Luận Đa Phương Thức\n"
            "OpenAI vừa phát hành GPT-5 với khả năng suy luận đa phương thức, "
            "cải thiện tạo code, và context window 1M token.\n"
            "🔗 [Đọc thêm](https://openai.com/blog/gpt5) | Nguồn: openai.com\n\n"
            "## 2. 🧬 DeepMind Đạt Bước Đột Phá Trong Dự Đoán Protein\n"
            "AlphaFold 3 dự đoán tương tác protein-protein với độ chính xác 95%, "
            "mở ra cơ hội cho phát triển thuốc.\n"
            "🔗 [Đọc thêm](https://deepmind.google/research/alphafold3) | Nguồn: deepmind.google\n\n"
            "## 3. ⚖️ EU Bắt Đầu Thực Thi Đạo Luật AI\n"
            "Liên minh Châu Âu chính thức thực thi quy định AI toàn diện.\n"
            "🔗 [Đọc thêm](https://ec.europa.eu/ai-act) | Nguồn: ec.europa.eu\n"
        ),
        "sources": [
            {"title": "GPT-5 Released", "url": "https://openai.com/blog/gpt5", "source": "openai.com"},
            {"title": "AlphaFold 3", "url": "https://deepmind.google/research/alphafold3", "source": "deepmind.google"},
            {"title": "EU AI Act", "url": "https://ec.europa.eu/ai-act", "source": "ec.europa.eu"},
        ],
        "article_count": 3,
        "language": "vi",
    }


@pytest.fixture
def sample_review_approved():
    """Output of Review Agent when summary is APPROVED."""
    return {
        "approved": True,
        "score": 9,
        "feedback": "Bản tin chất lượng cao, đầy đủ link, nguồn uy tín, format tốt.",
        "scores": {
            "accuracy": 9,
            "relevance": 10,
            "source_quality": 9,
            "completeness": 8,
            "format": 9,
        },
    }


@pytest.fixture
def sample_review_rejected():
    """Output of Review Agent when summary is REJECTED."""
    return {
        "approved": False,
        "score": 4,
        "feedback": "Thiếu link ở mục 2. Nguồn 'example.com' không uy tín. Cần thêm chi tiết cho mục 3.",
        "scores": {
            "accuracy": 6,
            "relevance": 7,
            "source_quality": 3,
            "completeness": 3,
            "format": 5,
        },
    }


@pytest.fixture
def sample_telegram_message():
    """Final message sent to Telegram."""
    return {
        "chat_id": "123456789",
        "text": "📰 Bản Tin AI - 22/03/2026\n...",
        "parse_mode": "Markdown",
    }


@pytest.fixture
def sample_gchat_message():
    """Final message sent to Google Chat."""
    return {
        "webhook_url": "https://chat.googleapis.com/v1/spaces/XXX/messages?key=YYY&token=ZZZ",
        "text": "📰 Bản Tin AI - 22/03/2026\n...",
    }


# ─────────────────────────────────────────────
# 🔧 Mock Factories
# ─────────────────────────────────────────────

@pytest.fixture
def mock_llm():
    """Mock ChatOpenAI LLM."""
    llm = MagicMock()
    llm.invoke = AsyncMock()
    llm.ainvoke = AsyncMock()
    return llm


@pytest.fixture
def mock_serpapi():
    """Mock SerpAPI wrapper."""
    api = MagicMock()
    api.run = MagicMock(return_value='{"organic_results": []}')
    api.arun = AsyncMock(return_value='{"organic_results": []}')
    return api


@pytest.fixture
def mock_mcp_client():
    """Mock MultiServerMCPClient for MCP tool access."""
    client = AsyncMock()
    client.get_tools = AsyncMock(return_value=[])
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    return client


@pytest.fixture
def mock_telegram_bot():
    """Mock python-telegram-bot Bot."""
    bot = AsyncMock()
    bot.send_message = AsyncMock(return_value=MagicMock(message_id=1))
    return bot


@pytest.fixture
def mock_requests_post():
    """Mock requests.post for Google Chat webhook."""
    with patch("requests.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=200, json=lambda: {"name": "spaces/xxx/messages/yyy"})
        yield mock_post


# ─────────────────────────────────────────────
# 🔌 MCP Server Fixtures
# ─────────────────────────────────────────────

@pytest.fixture
def mock_search_server_tools():
    """MCP Search Server tool definitions."""
    return [
        {"name": "search_google", "description": "Search Google via SerpAPI", "parameters": {"query": "str", "num_results": "int"}},
        {"name": "search_news", "description": "Search news by topic", "parameters": {"topic": "str", "days_back": "int"}},
    ]


@pytest.fixture
def mock_scraper_server_tools():
    """MCP Scraper Server tool definitions."""
    return [
        {"name": "scrape_url", "description": "Scrape URL content", "parameters": {"url": "str"}},
        {"name": "extract_article", "description": "Extract article text", "parameters": {"url": "str"}},
    ]


@pytest.fixture
def mock_notifier_server_tools():
    """MCP Notifier Server tool definitions."""
    return [
        {"name": "send_telegram", "description": "Send Telegram message", "parameters": {"message": "str"}},
        {"name": "send_gchat", "description": "Send Google Chat message", "parameters": {"message": "str"}},
    ]


# ─────────────────────────────────────────────
# 🔄 Edge-Case Data
# ─────────────────────────────────────────────

@pytest.fixture
def empty_search_results():
    return []


@pytest.fixture
def search_results_with_duplicates():
    return [
        {"title": "AI News", "snippet": "...", "link": "https://example.com/1", "source": "example.com"},
        {"title": "AI News", "snippet": "...", "link": "https://example.com/1", "source": "example.com"},
        {"title": "AI News 2", "snippet": "...", "link": "https://example.com/2", "source": "example.com"},
    ]


@pytest.fixture
def long_summary_over_4096_chars():
    """Summary exceeding Telegram's 4096 char limit."""
    return {
        "title": "📰 Bản Tin AI",
        "content": "A" * 5000,
        "sources": [],
        "article_count": 1,
        "language": "vi",
    }


@pytest.fixture
def malformed_planning_output():
    """Planning Agent returns unexpected format."""
    return {"invalid_key": "no queries here"}


@pytest.fixture
def partial_scrape_failures():
    """Mix of successful and failed scrapes."""
    return [
        {"url": "https://good.com", "content": "Article content", "success": True},
        {"url": "https://timeout.com", "content": None, "success": False, "error": "Timeout"},
        {"url": "https://403.com", "content": None, "success": False, "error": "HTTP 403"},
        {"url": "https://good2.com", "content": "Another article", "success": True},
    ]
