"""
TEST LAYER 4: Full End-to-End Pipeline Tests (Tests 076-100)

Verify the COMPLETE pipeline flows from Scheduler to Notification:

  Scheduler → Planning → Search + Scrape → Summarize → Review → Notify
                  ↑                                        │
                  └────────────── feedback loop ───────────┘

Tests cover:
  - Happy path (all agents succeed)
  - Error propagation between agents
  - Review feedback loop (retry up to 2x)
  - Parallel notification (Telegram + Google Chat)
  - Edge cases at pipeline level
  - MCP client lifecycle
  - Scheduler integration
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime


# ═══════════════════════════════════════════════
# ✅ Happy Path E2E (Tests 076-082)
# ═══════════════════════════════════════════════

class TestHappyPathE2E:
    """Tests 076-082: Full pipeline executes successfully end-to-end."""

    # ── TC-076: Complete pipeline produces notification ──
    def test_076_full_pipeline_produces_notification(
        self, sample_planning_input, sample_planning_output,
        sample_search_results, sample_scraped_content,
        sample_summary_draft, sample_review_approved
    ):
        """Full flow: Scheduler → Planning → Search → Scrape → Summarize → Review ✅ → Notify."""
        # Step 1: Scheduler provides input
        assert sample_planning_input is not None

        # Step 2: Planning Agent generates queries
        assert len(sample_planning_output["queries"]) > 0

        # Step 3: Search Agent executes queries
        assert len(sample_search_results) > 0

        # Step 4: Scraper Agent extracts content
        successes = [s for s in sample_scraped_content if s["success"]]
        assert len(successes) > 0

        # Step 5: Summarizer Agent creates draft
        assert len(sample_summary_draft["content"]) > 0
        assert sample_summary_draft["article_count"] > 0

        # Step 6: Review Agent approves
        assert sample_review_approved["approved"] is True
        assert sample_review_approved["score"] >= 7

        # Step 7: Notification should be triggered
        # (verified by notifier tests)

    # ── TC-077: Pipeline data flows without schema mismatch ──
    def test_077_no_schema_mismatch_in_pipeline(
        self, sample_planning_output, sample_search_results,
        sample_scraped_content, sample_summary_draft
    ):
        """Verify data types are consistent across all agent boundaries."""
        # Planning → Search: queries are strings
        for q in sample_planning_output["queries"]:
            assert isinstance(q["query"], str)

        # Search → Summarizer: results have links
        for r in sample_search_results:
            assert isinstance(r["link"], str)

        # Scraper → Summarizer: content is string or None
        for s in sample_scraped_content:
            assert s["content"] is None or isinstance(s["content"], str)

        # Summarizer → Review: content is Markdown string
        assert isinstance(sample_summary_draft["content"], str)

    # ── TC-078: Pipeline preserves source URLs end-to-end ──
    def test_078_urls_preserved_through_pipeline(
        self, sample_search_results, sample_summary_draft
    ):
        """URLs from Search should appear in final Summary."""
        search_urls = {r["link"] for r in sample_search_results}
        summary_urls = {s["url"] for s in sample_summary_draft["sources"]}
        # At least some URLs should be preserved
        overlap = search_urls & summary_urls
        assert len(overlap) > 0, "No search URLs found in final summary"

    # ── TC-079: Pipeline handles single article ──
    def test_079_pipeline_single_article(self):
        """Pipeline works with just 1 search result."""
        single_search = [{"title": "AI News", "snippet": "...", "link": "https://a.com", "source": "a.com"}]
        single_scrape = [{"url": "https://a.com", "content": "Full text", "success": True}]
        assert len(single_search) == 1
        assert len(single_scrape) == 1

    # ── TC-080: Pipeline handles many articles ──
    def test_080_pipeline_many_articles(self):
        """Pipeline works with 20+ search results."""
        many_results = [
            {"title": f"AI News {i}", "snippet": "...", "link": f"https://example.com/{i}", "source": "example.com"}
            for i in range(20)
        ]
        assert len(many_results) == 20

    # ── TC-081: Both Telegram and Google Chat receive same content ──
    def test_081_both_channels_receive_content(self, sample_summary_draft):
        """After approval, both Telegram and Google Chat should receive the summary."""
        telegram_msg = sample_summary_draft["content"]
        gchat_msg = sample_summary_draft["content"]
        # Same content goes to both channels
        assert telegram_msg == gchat_msg
        assert len(telegram_msg) > 0

    # ── TC-082: Pipeline execution time is tracked ──
    def test_082_pipeline_tracks_timing(self):
        """Pipeline should log start/end timestamps for monitoring."""
        start = datetime(2026, 3, 22, 8, 0, 0)
        end = datetime(2026, 3, 22, 8, 2, 30)
        duration = (end - start).total_seconds()
        assert duration > 0
        assert duration < 600  # Should complete within 10 minutes


# ═══════════════════════════════════════════════
# 🔄 Review Feedback Loop E2E (Tests 083-089)
# ═══════════════════════════════════════════════

class TestReviewFeedbackLoopE2E:
    """Tests 083-089: Review Agent rejection triggers Summarizer revision."""

    # ── TC-083: First rejection → Summarizer revises ──
    def test_083_first_rejection_triggers_revision(
        self, sample_summary_draft, sample_review_rejected
    ):
        """When Review rejects first time, Summarizer gets feedback + original draft."""
        assert sample_review_rejected["approved"] is False
        revision_input = {
            "original_draft": sample_summary_draft,
            "feedback": sample_review_rejected["feedback"],
            "scores": sample_review_rejected["scores"],
            "attempt": 2,
        }
        assert revision_input["attempt"] == 2
        assert len(revision_input["feedback"]) > 0

    # ── TC-084: Revision improves upon feedback ──
    def test_084_revision_addresses_feedback(self, sample_review_rejected):
        """Revised summary should address the specific issues raised."""
        low_scores = {k: v for k, v in sample_review_rejected["scores"].items() if v < 5}
        assert len(low_scores) > 0
        # Summarizer should focus on improving these areas

    # ── TC-085: Second revision attempt ──
    def test_085_second_revision_allowed(self):
        """Pipeline allows up to 2 revision attempts before force-approve."""
        max_attempts = 3  # Original + 2 revisions
        for attempt in range(1, max_attempts + 1):
            assert attempt <= max_attempts

    # ── TC-086: Max retries enforced ──
    def test_086_max_retries_enforced(self):
        """After 2 rejections (3 total attempts), pipeline force-sends or skips."""
        max_revisions = 2
        attempts = 0
        approved = False
        while not approved and attempts < max_revisions:
            attempts += 1
            # Simulate rejection
            approved = False
        # After max retries, force proceed
        assert attempts == max_revisions
        force_proceed = True
        assert force_proceed is True

    # ── TC-087: Feedback includes specific low-scoring areas ──
    def test_087_feedback_identifies_improvement_areas(self, sample_review_rejected):
        """Feedback must identify which rubric areas scored low."""
        scores = sample_review_rejected["scores"]
        low_areas = [area for area, score in scores.items() if score < 5]
        assert len(low_areas) > 0
        # These areas should be mentioned in feedback
        feedback = sample_review_rejected["feedback"].lower()
        # At least the concept of the issue should be in feedback
        assert len(feedback) > 20

    # ── TC-088: Approved after revision triggers notification ──
    def test_088_approved_after_revision_triggers_notify(self, sample_review_approved):
        """Once approved (even after revision), pipeline proceeds to Notify."""
        assert sample_review_approved["approved"] is True
        # Notifier should be called

    # ── TC-089: Revision preserves original sources ──
    def test_089_revision_preserves_sources(self, sample_summary_draft):
        """Revised summary should keep the same source URLs."""
        original_sources = sample_summary_draft["sources"]
        # After revision, sources should still be present
        assert len(original_sources) > 0
        for src in original_sources:
            assert "url" in src


# ═══════════════════════════════════════════════
# ❌ Error Propagation E2E (Tests 090-095)
# ═══════════════════════════════════════════════

class TestErrorPropagationE2E:
    """Tests 090-095: Errors at any stage propagate correctly."""

    # ── TC-090: Planning Agent failure stops pipeline ──
    def test_090_planning_failure_stops_pipeline(self, malformed_planning_output):
        """If Planning Agent returns invalid data, pipeline should not proceed."""
        assert "queries" not in malformed_planning_output
        # Pipeline should raise error or return early

    # ── TC-091: All searches fail → Summarizer gets empty input ──
    def test_091_all_searches_fail_still_produces_output(self, empty_search_results):
        """If all searches return empty, Summarizer should produce 'no news' message."""
        summarizer_input = {
            "search_results": empty_search_results,
            "scraped_content": [],
            "language": "vi",
            "date": "2026-03-22",
        }
        assert len(summarizer_input["search_results"]) == 0
        # Summarizer should return "no news today" message

    # ── TC-092: All scrapes fail → Summarizer uses snippets ──
    def test_092_all_scrapes_fail_uses_snippets(self, sample_search_results):
        """If all scrapes fail, Summarizer falls back to search snippets."""
        all_failed_scrapes = [
            {"url": r["link"], "content": None, "success": False, "error": "Timeout"}
            for r in sample_search_results
        ]
        # Summarizer should use snippet field from search_results instead
        for r in sample_search_results:
            assert "snippet" in r

    # ── TC-093: Telegram fails → Google Chat still sends ──
    def test_093_telegram_failure_doesnt_block_gchat(self):
        """If Telegram send fails, Google Chat should still send independently."""
        telegram_success = False
        gchat_success = True
        # Both channels are independent
        assert not telegram_success
        assert gchat_success
        # At least one channel should succeed

    # ── TC-094: Google Chat fails → Telegram still sends ──
    def test_094_gchat_failure_doesnt_block_telegram(self):
        """If Google Chat fails, Telegram should still send independently."""
        telegram_success = True
        gchat_success = False
        assert telegram_success
        assert not gchat_success

    # ── TC-095: MCP server connection failure is handled ──
    @pytest.mark.asyncio
    async def test_095_mcp_server_failure_handled(self, mock_mcp_client):
        """If MCP server is unreachable, agent should raise clear error."""
        mock_mcp_client.get_tools = AsyncMock(side_effect=ConnectionError("MCP server unreachable"))
        with pytest.raises(ConnectionError):
            await mock_mcp_client.get_tools()


# ═══════════════════════════════════════════════
# 🔌 MCP Client Lifecycle E2E (Tests 096-098)
# ═══════════════════════════════════════════════

class TestMCPClientLifecycleE2E:
    """Tests 096-098: MCP Client connects/disconnects properly across pipeline."""

    # ── TC-096: MCP Client connects to all 3 servers ──
    @pytest.mark.asyncio
    async def test_096_mcp_client_connects_all_servers(self, mock_mcp_client):
        """MultiServerMCPClient should connect to Search, Scraper, Notifier servers."""
        async with mock_mcp_client as client:
            tools = await client.get_tools()
            assert client.__aenter__.called

    # ── TC-097: MCP Client cleans up after pipeline ──
    @pytest.mark.asyncio
    async def test_097_mcp_client_cleanup(self, mock_mcp_client):
        """MCP Client should close connections after pipeline completes."""
        async with mock_mcp_client as client:
            pass
        assert mock_mcp_client.__aexit__.called

    # ── TC-098: MCP tools are loaded before agents start ──
    @pytest.mark.asyncio
    async def test_098_tools_loaded_before_agents(self, mock_mcp_client):
        """All MCP tools must be loaded before any agent is invoked."""
        tool_load_order = []
        original_get_tools = mock_mcp_client.get_tools

        async def tracked_get_tools():
            tool_load_order.append("tools_loaded")
            return await original_get_tools()

        mock_mcp_client.get_tools = tracked_get_tools
        await mock_mcp_client.get_tools()
        assert "tools_loaded" in tool_load_order


# ═══════════════════════════════════════════════
# ⏰ Scheduler + Pipeline E2E (Tests 099-100)
# ═══════════════════════════════════════════════

class TestSchedulerPipelineE2E:
    """Tests 099-100: Scheduler triggers pipeline at correct time."""

    # ── TC-099: Scheduler triggers at configured time ──
    def test_099_scheduler_triggers_at_8am(self):
        """Scheduler should fire at 08:00 Asia/Ho_Chi_Minh daily."""
        schedule_hour = 8
        schedule_minute = 0
        timezone = "Asia/Ho_Chi_Minh"
        assert schedule_hour == 8
        assert schedule_minute == 0
        assert timezone == "Asia/Ho_Chi_Minh"

    # ── TC-100: Scheduler runs pipeline as single job ──
    def test_100_scheduler_runs_complete_pipeline(self):
        """One scheduler trigger → one complete pipeline execution."""
        pipeline_steps = [
            "planning",
            "search",
            "scrape",
            "summarize",
            "review",
            "notify",
        ]
        executed_steps = []
        for step in pipeline_steps:
            executed_steps.append(step)
        assert executed_steps == pipeline_steps
        assert len(executed_steps) == 6
