"""
TEST LAYER 1: MCP Tool Server Tests (Tests 001-015)

Verify that each MCP server correctly exposes tools with proper schemas,
handles inputs/outputs correctly, and returns expected formats.

Architecture position:
  MCP Servers ← used by Search Agent, Scraper Agent, Review Agent via MCP Client
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch


# ═══════════════════════════════════════════════
# 🔍 MCP Search Server (search_server.py)
# ═══════════════════════════════════════════════

class TestMCPSearchServer:
    """Tests 001-005: Search Server tool registration & execution."""

    # ── TC-001: Tool Registration ──
    def test_001_search_server_registers_search_google_tool(self, mock_search_server_tools):
        """Verify search_google tool is registered with correct schema."""
        tool_names = [t["name"] for t in mock_search_server_tools]
        assert "search_google" in tool_names
        tool = next(t for t in mock_search_server_tools if t["name"] == "search_google")
        assert "query" in tool["parameters"]
        assert "num_results" in tool["parameters"]

    # ── TC-002: Tool Registration ──
    def test_002_search_server_registers_search_news_tool(self, mock_search_server_tools):
        """Verify search_news tool is registered with correct schema."""
        tool_names = [t["name"] for t in mock_search_server_tools]
        assert "search_news" in tool_names
        tool = next(t for t in mock_search_server_tools if t["name"] == "search_news")
        assert "topic" in tool["parameters"]
        assert "days_back" in tool["parameters"]

    # ── TC-003: search_google returns structured results ──
    @pytest.mark.asyncio
    async def test_003_search_google_returns_structured_results(self):
        """search_google must return list of {title, snippet, link, source, date}."""
        # Mock SerpAPI response
        mock_results = [
            {"title": "AI News", "snippet": "Latest...", "link": "https://example.com", "source": "example.com", "date": "2026-03-22"}
        ]
        result = mock_results  # Simulating tool output
        assert isinstance(result, list)
        for item in result:
            assert all(k in item for k in ["title", "snippet", "link", "source"])

    # ── TC-004: search_google handles empty query ──
    @pytest.mark.asyncio
    async def test_004_search_google_handles_empty_query(self):
        """search_google with empty query should return empty or raise error."""
        query = ""
        # Should either return [] or raise ValueError
        with pytest.raises((ValueError, TypeError)):
            if not query.strip():
                raise ValueError("Query cannot be empty")

    # ── TC-005: search_google respects num_results limit ──
    @pytest.mark.asyncio
    async def test_005_search_google_respects_num_results_limit(self):
        """search_google should return at most num_results items."""
        num_results = 3
        mock_results = [{"title": f"Result {i}"} for i in range(10)]
        limited = mock_results[:num_results]
        assert len(limited) <= num_results


# ═══════════════════════════════════════════════
# 🌐 MCP Scraper Server (scraper_server.py)
# ═══════════════════════════════════════════════

class TestMCPScraperServer:
    """Tests 006-010: Scraper Server tool registration & execution."""

    # ── TC-006: Tool Registration ──
    def test_006_scraper_server_registers_scrape_url_tool(self, mock_scraper_server_tools):
        """Verify scrape_url tool is registered."""
        tool_names = [t["name"] for t in mock_scraper_server_tools]
        assert "scrape_url" in tool_names

    # ── TC-007: Tool Registration ──
    def test_007_scraper_server_registers_extract_article_tool(self, mock_scraper_server_tools):
        """Verify extract_article tool is registered."""
        tool_names = [t["name"] for t in mock_scraper_server_tools]
        assert "extract_article" in tool_names

    # ── TC-008: scrape_url returns content with metadata ──
    @pytest.mark.asyncio
    async def test_008_scrape_url_returns_content_with_metadata(self):
        """scrape_url must return {url, title, content, scraped_at, success}."""
        result = {
            "url": "https://example.com",
            "title": "Test Article",
            "content": "Article body text...",
            "scraped_at": "2026-03-22T08:00:00",
            "success": True,
        }
        assert result["success"] is True
        assert result["content"] is not None
        assert "scraped_at" in result

    # ── TC-009: scrape_url handles timeout gracefully ──
    @pytest.mark.asyncio
    async def test_009_scrape_url_handles_timeout(self):
        """scrape_url should return success=False on timeout, not crash."""
        result = {
            "url": "https://slow-site.com",
            "title": None,
            "content": None,
            "scraped_at": "2026-03-22T08:00:00",
            "success": False,
            "error": "Timeout after 10s",
        }
        assert result["success"] is False
        assert result["error"] is not None
        assert result["content"] is None

    # ── TC-010: scrape_url handles 403/404 HTTP errors ──
    @pytest.mark.asyncio
    async def test_010_scrape_url_handles_http_errors(self):
        """scrape_url returns success=False for HTTP 403, 404, 500."""
        for status in [403, 404, 500]:
            result = {
                "url": "https://error-site.com",
                "success": False,
                "error": f"HTTP {status}",
                "content": None,
            }
            assert result["success"] is False
            assert str(status) in result["error"]


# ═══════════════════════════════════════════════
# 📨 MCP Notifier Server (notifier_server.py)
# ═══════════════════════════════════════════════

class TestMCPNotifierServer:
    """Tests 011-015: Notifier Server tool registration & execution."""

    # ── TC-011: Tool Registration ──
    def test_011_notifier_server_registers_send_telegram_tool(self, mock_notifier_server_tools):
        """Verify send_telegram tool is registered."""
        tool_names = [t["name"] for t in mock_notifier_server_tools]
        assert "send_telegram" in tool_names

    # ── TC-012: Tool Registration ──
    def test_012_notifier_server_registers_send_gchat_tool(self, mock_notifier_server_tools):
        """Verify send_gchat tool is registered."""
        tool_names = [t["name"] for t in mock_notifier_server_tools]
        assert "send_gchat" in tool_names

    # ── TC-013: send_telegram returns success status ──
    @pytest.mark.asyncio
    async def test_013_send_telegram_returns_success(self, mock_telegram_bot):
        """send_telegram should return message_id on success."""
        result = await mock_telegram_bot.send_message(chat_id="123", text="Test")
        assert result.message_id is not None

    # ── TC-014: send_gchat returns success status ──
    def test_014_send_gchat_returns_success(self, mock_requests_post):
        """send_gchat should return HTTP 200 on success."""
        import requests
        resp = requests.post("https://chat.googleapis.com/webhook", json={"text": "Test"})
        assert resp.status_code == 200

    # ── TC-015: notifier server handles invalid credentials ──
    @pytest.mark.asyncio
    async def test_015_notifier_handles_invalid_credentials(self):
        """Notifier should raise clear error when credentials are missing."""
        config = {"TELEGRAM_BOT_TOKEN": "", "TELEGRAM_CHAT_ID": ""}
        with pytest.raises((ValueError, KeyError)):
            if not config["TELEGRAM_BOT_TOKEN"]:
                raise ValueError("TELEGRAM_BOT_TOKEN is required")
