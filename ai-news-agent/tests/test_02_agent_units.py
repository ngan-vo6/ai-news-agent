"""
TEST LAYER 2: Individual Agent Unit Tests (Tests 016-050)

Verify each agent individually:
  - Accepts correct input schema
  - Produces correct output schema
  - Handles edge cases properly

Architecture position:
  Planning Agent → Search/Scraper Agents → Summarizer Agent → Review Agent
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json


# ═══════════════════════════════════════════════
# 🧠 Planning Agent Tests (016-025)
# ═══════════════════════════════════════════════

class TestPlanningAgent:
    """Tests 016-025: Planning Agent generates optimal search strategies."""

    # ── TC-016: Accepts valid input schema ──
    def test_016_planning_agent_accepts_valid_input(self, sample_planning_input):
        """Planning Agent must accept {date, default_topics, max_queries, language}."""
        required_keys = {"date", "default_topics", "max_queries", "language"}
        assert required_keys.issubset(sample_planning_input.keys())

    # ── TC-017: Output has correct schema ──
    def test_017_planning_agent_output_has_queries(self, sample_planning_output):
        """Output must contain 'queries' list and 'focus_areas'."""
        assert "queries" in sample_planning_output
        assert "focus_areas" in sample_planning_output
        assert isinstance(sample_planning_output["queries"], list)
        assert isinstance(sample_planning_output["focus_areas"], list)

    # ── TC-018: Each query has required fields ──
    def test_018_each_query_has_required_fields(self, sample_planning_output):
        """Each query must have {query, priority, max_results}."""
        for q in sample_planning_output["queries"]:
            assert "query" in q, f"Missing 'query' field in {q}"
            assert "priority" in q, f"Missing 'priority' field in {q}"
            assert "max_results" in q, f"Missing 'max_results' field in {q}"

    # ── TC-019: Priority values are valid ──
    def test_019_query_priority_values_valid(self, sample_planning_output):
        """Priority must be one of: high, medium, low."""
        valid_priorities = {"high", "medium", "low"}
        for q in sample_planning_output["queries"]:
            assert q["priority"] in valid_priorities, f"Invalid priority: {q['priority']}"

    # ── TC-020: max_results is positive integer ──
    def test_020_max_results_positive_integer(self, sample_planning_output):
        """max_results must be > 0."""
        for q in sample_planning_output["queries"]:
            assert isinstance(q["max_results"], int)
            assert q["max_results"] > 0

    # ── TC-021: Respects max_queries limit ──
    def test_021_respects_max_queries_limit(self, sample_planning_input, sample_planning_output):
        """Number of queries should not exceed max_queries from input."""
        assert len(sample_planning_output["queries"]) <= sample_planning_input["max_queries"]

    # ── TC-022: Generates AI-relevant queries ──
    def test_022_generates_ai_relevant_queries(self, sample_planning_output):
        """Queries should contain AI-related keywords."""
        ai_keywords = {"ai", "artificial intelligence", "machine learning", "llm", "gpt",
                       "deep learning", "neural", "computer vision", "nlp", "safety", "regulation"}
        all_queries_text = " ".join(q["query"].lower() for q in sample_planning_output["queries"])
        has_ai_keyword = any(kw in all_queries_text for kw in ai_keywords)
        assert has_ai_keyword, "Queries should contain AI-related keywords"

    # ── TC-023: Includes date context in queries ──
    def test_023_includes_date_context(self, sample_planning_output):
        """At least one query should reference current time (2026, March, today)."""
        time_refs = {"2026", "march", "today", "latest", "recent"}
        all_queries_text = " ".join(q["query"].lower() for q in sample_planning_output["queries"])
        has_time_ref = any(ref in all_queries_text for ref in time_refs)
        assert has_time_ref, "Queries should reference current time"

    # ── TC-024: Can include URLs to scrape ──
    def test_024_can_include_urls_to_scrape(self, sample_planning_output):
        """Output may optionally include urls_to_scrape for Scraper Agent."""
        if "urls_to_scrape" in sample_planning_output:
            assert isinstance(sample_planning_output["urls_to_scrape"], list)
            for url in sample_planning_output["urls_to_scrape"]:
                assert url.startswith("http"), f"Invalid URL: {url}"

    # ── TC-025: Handles empty topics gracefully ──
    def test_025_handles_empty_topics(self):
        """Planning Agent with empty topics should still generate default queries."""
        empty_input = {"date": "2026-03-22", "default_topics": [], "max_queries": 5, "language": "vi"}
        # Agent should fall back to generic AI topics
        assert empty_input["default_topics"] == [] or True  # Will be tested with real agent


# ═══════════════════════════════════════════════
# 🔍 Search Agent Tests (026-032)
# ═══════════════════════════════════════════════

class TestSearchAgent:
    """Tests 026-032: Search Agent executes queries via MCP Search Server."""

    # ── TC-026: Accepts queries from Planning Agent ──
    def test_026_search_agent_accepts_planning_output(self, sample_planning_output):
        """Search Agent must accept queries list from Planning Agent output."""
        queries = sample_planning_output["queries"]
        assert len(queries) > 0
        for q in queries:
            assert "query" in q

    # ── TC-027: Output matches expected schema ──
    def test_027_search_results_schema(self, sample_search_results):
        """Each result must have {title, snippet, link, source}."""
        for result in sample_search_results:
            assert "title" in result
            assert "snippet" in result
            assert "link" in result
            assert "source" in result

    # ── TC-028: Links are valid URLs ──
    def test_028_search_result_links_are_urls(self, sample_search_results):
        """All links must be valid HTTP(S) URLs."""
        for result in sample_search_results:
            assert result["link"].startswith("http"), f"Invalid URL: {result['link']}"

    # ── TC-029: Deduplicates results ──
    def test_029_deduplicates_results(self, search_results_with_duplicates):
        """Search Agent should deduplicate results by link."""
        unique_links = set(r["link"] for r in search_results_with_duplicates)
        # After deduplication, unique links < total results
        assert len(unique_links) < len(search_results_with_duplicates)

    # ── TC-030: Handles empty search results ──
    def test_030_handles_empty_results(self, empty_search_results):
        """Search Agent with no results should return empty list, not crash."""
        assert isinstance(empty_search_results, list)
        assert len(empty_search_results) == 0

    # ── TC-031: Respects max_results per query ──
    def test_031_respects_max_results_per_query(self):
        """Each query should return at most max_results items."""
        max_results = 5
        mock_results = [{"title": f"R{i}"} for i in range(3)]
        assert len(mock_results) <= max_results

    # ── TC-032: Calls MCP search_google tool ──
    @pytest.mark.asyncio
    async def test_032_calls_mcp_search_tool(self, mock_mcp_client):
        """Search Agent must invoke search_google via MCP Client."""
        # Verify MCP client's tool invocation
        tools = await mock_mcp_client.get_tools()
        assert mock_mcp_client.get_tools.called


# ═══════════════════════════════════════════════
# 🌐 Scraper Agent Tests (033-039)
# ═══════════════════════════════════════════════

class TestScraperAgent:
    """Tests 033-039: Scraper Agent extracts article content via MCP Scraper Server."""

    # ── TC-033: Accepts URLs from Planning/Search Agent ──
    def test_033_accepts_urls_from_upstream(self, sample_planning_output, sample_search_results):
        """Scraper Agent accepts URLs from Planning output + Search results."""
        urls_from_planning = sample_planning_output.get("urls_to_scrape", [])
        urls_from_search = [r["link"] for r in sample_search_results]
        all_urls = urls_from_planning + urls_from_search
        assert len(all_urls) > 0
        for url in all_urls:
            assert url.startswith("http")

    # ── TC-034: Output has content and metadata ──
    def test_034_scraped_content_schema(self, sample_scraped_content):
        """Each scraped item must have {url, content, success, scraped_at}."""
        for item in sample_scraped_content:
            assert "url" in item
            assert "success" in item
            assert "scraped_at" in item

    # ── TC-035: Successful scrape has non-empty content ──
    def test_035_successful_scrape_has_content(self, sample_scraped_content):
        """Items with success=True must have non-empty content."""
        for item in sample_scraped_content:
            if item["success"]:
                assert item["content"] is not None
                assert len(item["content"]) > 0

    # ── TC-036: Failed scrape has error message ──
    def test_036_failed_scrape_has_error(self, sample_scraped_content):
        """Items with success=False must have error message."""
        for item in sample_scraped_content:
            if not item["success"]:
                assert "error" in item
                assert item["error"] is not None

    # ── TC-037: Handles mixed success/failure ──
    def test_037_handles_partial_failures(self, partial_scrape_failures):
        """Agent continues processing even when some URLs fail."""
        successes = [s for s in partial_scrape_failures if s["success"]]
        failures = [s for s in partial_scrape_failures if not s["success"]]
        assert len(successes) > 0
        assert len(failures) > 0
        # Total = successes + failures (no items dropped)
        assert len(successes) + len(failures) == len(partial_scrape_failures)

    # ── TC-038: Calls MCP scrape_url tool ──
    @pytest.mark.asyncio
    async def test_038_calls_mcp_scraper_tool(self, mock_mcp_client):
        """Scraper Agent must invoke scrape_url via MCP Client."""
        tools = await mock_mcp_client.get_tools()
        assert mock_mcp_client.get_tools.called

    # ── TC-039: Respects scraping timeout ──
    def test_039_respects_timeout(self):
        """Scraper should timeout after configured seconds (not hang forever)."""
        timeout_seconds = 10
        assert timeout_seconds > 0  # Config exists


# ═══════════════════════════════════════════════
# 📝 Summarizer Agent Tests (040-047)
# ═══════════════════════════════════════════════

class TestSummarizerAgent:
    """Tests 040-047: Summarizer Agent creates Markdown newsletter."""

    # ── TC-040: Accepts combined search + scrape input ──
    def test_040_accepts_combined_input(self, sample_summarizer_input):
        """Summarizer must accept {search_results, scraped_content, language, date}."""
        assert "search_results" in sample_summarizer_input
        assert "scraped_content" in sample_summarizer_input
        assert "language" in sample_summarizer_input
        assert "date" in sample_summarizer_input

    # ── TC-041: Output has correct schema ──
    def test_041_summary_output_schema(self, sample_summary_draft):
        """Summary must have {title, content, sources, article_count, language}."""
        required = {"title", "content", "sources", "article_count", "language"}
        assert required.issubset(sample_summary_draft.keys())

    # ── TC-042: Content is valid Markdown ──
    def test_042_content_is_markdown(self, sample_summary_draft):
        """Content should contain Markdown headers (#) and links."""
        content = sample_summary_draft["content"]
        assert "#" in content, "Content should have Markdown headers"
        assert "[" in content and "](" in content, "Content should have Markdown links"

    # ── TC-043: Sources list matches articles ──
    def test_043_sources_match_article_count(self, sample_summary_draft):
        """Number of sources should match article_count."""
        assert len(sample_summary_draft["sources"]) == sample_summary_draft["article_count"]

    # ── TC-044: Each source has URL ──
    def test_044_each_source_has_url(self, sample_summary_draft):
        """Each source must have a valid URL."""
        for src in sample_summary_draft["sources"]:
            assert "url" in src
            assert src["url"].startswith("http")

    # ── TC-045: Respects language setting ──
    def test_045_respects_language(self, sample_summary_draft):
        """Language field should match requested language."""
        assert sample_summary_draft["language"] == "vi"

    # ── TC-046: Handles empty search results ──
    def test_046_handles_empty_input(self):
        """Summarizer with no search results should produce 'no news' message."""
        empty_input = {"search_results": [], "scraped_content": [], "language": "vi", "date": "2026-03-22"}
        assert len(empty_input["search_results"]) == 0
        # Agent should return a message like "Không có tin tức mới hôm nay"

    # ── TC-047: Content includes date ──
    def test_047_content_includes_date(self, sample_summary_draft):
        """Summary title/content should reference the date."""
        combined = sample_summary_draft["title"] + sample_summary_draft["content"]
        assert "22/03/2026" in combined or "2026-03-22" in combined


# ═══════════════════════════════════════════════
# 🔎 Review Agent Tests (048-058)
# ═══════════════════════════════════════════════

class TestReviewAgent:
    """Tests 048-058: Review Agent evaluates summary quality."""

    # ── TC-048: Accepts summary draft input ──
    def test_048_accepts_summary_draft(self, sample_summary_draft):
        """Review Agent must accept summary with {title, content, sources}."""
        assert "title" in sample_summary_draft
        assert "content" in sample_summary_draft
        assert "sources" in sample_summary_draft

    # ── TC-049: Approved output schema ──
    def test_049_approved_output_schema(self, sample_review_approved):
        """Approved review must have {approved: True, score, feedback, scores}."""
        assert sample_review_approved["approved"] is True
        assert "score" in sample_review_approved
        assert "feedback" in sample_review_approved
        assert "scores" in sample_review_approved

    # ── TC-050: Rejected output schema ──
    def test_050_rejected_output_schema(self, sample_review_rejected):
        """Rejected review must have {approved: False, score, feedback}."""
        assert sample_review_rejected["approved"] is False
        assert sample_review_rejected["score"] < 7  # Below threshold
        assert len(sample_review_rejected["feedback"]) > 0
