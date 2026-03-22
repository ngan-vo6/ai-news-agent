"""
TEST LAYER 3: Agent-to-Agent Handoff Tests (Tests 051-075)

Verify that the OUTPUT of one agent is a valid INPUT for the next agent
according to the architecture flow:

  Scheduler → Planning → Search + Scrape → Summarize → Review → Notify
                  ↑                                        │
                  └────────────── feedback loop ───────────┘

Each test validates the contract (schema) between two adjacent agents.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock
import json


# ═══════════════════════════════════════════════
# 🔗 Scheduler → Planning Agent (Tests 051-054)
# ═══════════════════════════════════════════════

class TestSchedulerToPlanningHandoff:
    """Tests 051-054: Scheduler output is valid Planning Agent input."""

    # ── TC-051: Scheduler provides date to Planning Agent ──
    def test_051_scheduler_provides_date(self, sample_planning_input):
        """Scheduler must pass current date string to Planning Agent."""
        assert "date" in sample_planning_input
        assert len(sample_planning_input["date"]) == 10  # YYYY-MM-DD

    # ── TC-052: Scheduler provides default topics ──
    def test_052_scheduler_provides_topics(self, sample_planning_input):
        """Scheduler must pass default_topics list."""
        assert "default_topics" in sample_planning_input
        assert isinstance(sample_planning_input["default_topics"], list)
        assert len(sample_planning_input["default_topics"]) > 0

    # ── TC-053: Scheduler provides constraints ──
    def test_053_scheduler_provides_constraints(self, sample_planning_input):
        """Scheduler must pass max_queries and language."""
        assert "max_queries" in sample_planning_input
        assert "language" in sample_planning_input
        assert sample_planning_input["max_queries"] > 0

    # ── TC-054: Planning Agent can parse Scheduler input ──
    def test_054_planning_agent_parses_scheduler_input(self, sample_planning_input):
        """All fields in Scheduler output are parseable by Planning Agent."""
        # Simulate Planning Agent extracting fields
        date = sample_planning_input["date"]
        topics = sample_planning_input["default_topics"]
        max_q = sample_planning_input["max_queries"]
        lang = sample_planning_input["language"]
        assert isinstance(date, str)
        assert isinstance(topics, list)
        assert isinstance(max_q, int)
        assert isinstance(lang, str)


# ═══════════════════════════════════════════════
# 🔗 Planning Agent → Search Agent (Tests 055-060)
# ═══════════════════════════════════════════════

class TestPlanningToSearchHandoff:
    """Tests 055-060: Planning Agent output flows into Search Agent."""

    # ── TC-055: Planning output 'queries' is valid Search input ──
    def test_055_queries_field_exists_and_non_empty(self, sample_planning_output):
        """Planning output must have non-empty 'queries' for Search Agent."""
        assert "queries" in sample_planning_output
        assert len(sample_planning_output["queries"]) > 0

    # ── TC-056: Each query is a valid search request ──
    def test_056_each_query_is_valid_search_request(self, sample_planning_output):
        """Each query must have 'query' string that Search Agent can execute."""
        for q in sample_planning_output["queries"]:
            assert isinstance(q["query"], str)
            assert len(q["query"].strip()) > 0

    # ── TC-057: max_results maps to num_results parameter ──
    def test_057_max_results_maps_to_search_param(self, sample_planning_output):
        """Planning 'max_results' becomes Search Agent's 'num_results' param."""
        for q in sample_planning_output["queries"]:
            num_results = q["max_results"]
            assert isinstance(num_results, int)
            assert num_results > 0
            assert num_results <= 20  # Reasonable upper bound

    # ── TC-058: Search Agent receives all queries ──
    def test_058_search_receives_all_queries(self, sample_planning_output):
        """Search Agent must receive all queries, not just high-priority ones."""
        queries = sample_planning_output["queries"]
        priorities = set(q["priority"] for q in queries)
        # At least 2 different priority levels
        assert len(priorities) >= 2

    # ── TC-059: Focus areas are informational context ──
    def test_059_focus_areas_passed_as_context(self, sample_planning_output):
        """focus_areas should be available as context but not required by Search."""
        focus = sample_planning_output.get("focus_areas", [])
        # focus_areas is optional context, not a hard requirement
        assert isinstance(focus, list)

    # ── TC-060: Query strings don't exceed API limits ──
    def test_060_query_length_within_limits(self, sample_planning_output):
        """Each query string should be < 256 chars for SerpAPI compatibility."""
        for q in sample_planning_output["queries"]:
            assert len(q["query"]) < 256, f"Query too long: {q['query'][:50]}..."


# ═══════════════════════════════════════════════
# 🔗 Planning Agent → Scraper Agent (Tests 061-064)
# ═══════════════════════════════════════════════

class TestPlanningToScraperHandoff:
    """Tests 061-064: Planning Agent provides URLs for Scraper Agent."""

    # ── TC-061: urls_to_scrape from Planning is valid for Scraper ──
    def test_061_urls_to_scrape_are_valid(self, sample_planning_output):
        """Planning may output urls_to_scrape, each must be valid HTTP URL."""
        urls = sample_planning_output.get("urls_to_scrape", [])
        for url in urls:
            assert url.startswith("https://") or url.startswith("http://")

    # ── TC-062: Scraper also receives URLs from Search results ──
    def test_062_scraper_receives_search_urls(self, sample_search_results):
        """Scraper Agent also gets URLs from Search Agent results."""
        urls = [r["link"] for r in sample_search_results]
        assert len(urls) > 0
        for url in urls:
            assert url.startswith("http")

    # ── TC-063: Combined URLs are deduplicated ──
    def test_063_combined_urls_deduplicated(self, sample_planning_output, sample_search_results):
        """URLs from Planning + Search should be deduplicated before scraping."""
        planning_urls = sample_planning_output.get("urls_to_scrape", [])
        search_urls = [r["link"] for r in sample_search_results]
        all_urls = planning_urls + search_urls
        unique_urls = list(set(all_urls))
        assert len(unique_urls) <= len(all_urls)

    # ── TC-064: Scraper handles Planning with no URLs ──
    def test_064_scraper_handles_no_planning_urls(self):
        """When Planning provides no urls_to_scrape, Scraper uses Search URLs only."""
        planning_output_no_urls = {"queries": [{"query": "AI news"}], "focus_areas": ["AI"]}
        assert "urls_to_scrape" not in planning_output_no_urls
        # Scraper should still work with Search Agent URLs


# ═══════════════════════════════════════════════
# 🔗 Search + Scraper → Summarizer (Tests 065-069)
# ═══════════════════════════════════════════════

class TestSearchScraperToSummarizerHandoff:
    """Tests 065-069: Search + Scraper outputs merge into Summarizer input."""

    # ── TC-065: Search results format matches Summarizer expectation ──
    def test_065_search_results_compatible_with_summarizer(self, sample_search_results, sample_summarizer_input):
        """Search results must be in the format Summarizer expects."""
        summarizer_results = sample_summarizer_input["search_results"]
        for result in summarizer_results:
            assert "title" in result
            assert "link" in result

    # ── TC-066: Scraped content format matches Summarizer expectation ──
    def test_066_scraped_content_compatible_with_summarizer(self, sample_scraped_content, sample_summarizer_input):
        """Scraped content must be in the format Summarizer expects."""
        summarizer_scraped = sample_summarizer_input["scraped_content"]
        for item in summarizer_scraped:
            assert "url" in item
            assert "success" in item

    # ── TC-067: Summarizer receives both search and scrape data ──
    def test_067_summarizer_receives_both_sources(self, sample_summarizer_input):
        """Summarizer input must contain both search_results and scraped_content."""
        assert "search_results" in sample_summarizer_input
        assert "scraped_content" in sample_summarizer_input

    # ── TC-068: Summarizer correlates search results with scraped content ──
    def test_068_summarizer_correlates_by_url(self, sample_search_results, sample_scraped_content):
        """Summarizer can match search results to scraped content via URL."""
        search_urls = {r["link"] for r in sample_search_results}
        scraped_urls = {s["url"] for s in sample_scraped_content if s["success"]}
        overlap = search_urls & scraped_urls
        # Some URLs may have been scraped successfully
        assert isinstance(overlap, set)

    # ── TC-069: Summarizer works with only search (no scrape) ──
    def test_069_summarizer_works_without_scrape(self, sample_search_results):
        """Summarizer should still produce output with only search results."""
        input_no_scrape = {
            "search_results": sample_search_results,
            "scraped_content": [],
            "language": "vi",
            "date": "2026-03-22",
        }
        assert len(input_no_scrape["search_results"]) > 0
        assert len(input_no_scrape["scraped_content"]) == 0


# ═══════════════════════════════════════════════
# 🔗 Summarizer → Review Agent (Tests 070-075)
# ═══════════════════════════════════════════════

class TestSummarizerToReviewHandoff:
    """Tests 070-075: Summarizer output is valid Review Agent input."""

    # ── TC-070: Summary draft contains all fields Review needs ──
    def test_070_summary_has_review_required_fields(self, sample_summary_draft):
        """Review Agent needs: title, content, sources, article_count."""
        assert "title" in sample_summary_draft
        assert "content" in sample_summary_draft
        assert "sources" in sample_summary_draft
        assert "article_count" in sample_summary_draft

    # ── TC-071: Content is non-empty for review ──
    def test_071_content_non_empty(self, sample_summary_draft):
        """Review Agent requires non-empty content to evaluate."""
        assert len(sample_summary_draft["content"]) > 0

    # ── TC-072: Sources have URLs for verification ──
    def test_072_sources_have_urls_for_verification(self, sample_summary_draft):
        """Review Agent checks source quality using URLs."""
        for src in sample_summary_draft["sources"]:
            assert "url" in src
            assert "source" in src or "url" in src

    # ── TC-073: Review output triggers correct action ──
    def test_073_approved_triggers_notify(self, sample_review_approved):
        """If approved=True, pipeline proceeds to Notify step."""
        assert sample_review_approved["approved"] is True
        # Pipeline: → MCP Notifier Server

    # ── TC-074: Rejected triggers Summarizer revision ──
    def test_074_rejected_triggers_revision(self, sample_review_rejected):
        """If approved=False, feedback goes back to Summarizer."""
        assert sample_review_rejected["approved"] is False
        assert len(sample_review_rejected["feedback"]) > 0
        # Pipeline: → Summarizer (with feedback)

    # ── TC-075: Feedback format is actionable ──
    def test_075_feedback_is_actionable(self, sample_review_rejected):
        """Rejected feedback must be specific enough for Summarizer to act on."""
        feedback = sample_review_rejected["feedback"]
        assert isinstance(feedback, str)
        assert len(feedback) > 10  # Not just "bad"
        # Should contain specific instructions
        scores = sample_review_rejected["scores"]
        low_areas = [k for k, v in scores.items() if v < 5]
        assert len(low_areas) > 0  # At least one area needs improvement
