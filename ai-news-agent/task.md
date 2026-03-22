# AI News Agent System - Task Tracker

## Planning
- [x] Research LangChain, Telegram Bot, Google Chat, MCP
- [/] Write implementation plan (multi-agent + MCP)
- [ ] Get user approval on plan

## Implementation
- [ ] Set up project structure and dependencies
- [ ] Create `config.py` + `.env.example`
- [ ] Build MCP servers:
  - [ ] `search_server.py` — SerpAPI tools
  - [ ] `scraper_server.py` — Web scraping tools
  - [ ] `notifier_server.py` — Telegram + GChat tools
- [ ] Build agents:
  - [ ] `planning_agent.py` — 🧠 Planning Agent
  - [ ] `search_agent.py` — 🔍 Search Agent
  - [ ] `scraper_agent.py` — 🌐 Scraper Agent
  - [ ] `summarizer_agent.py` — 📝 Summarizer Agent
  - [ ] `review_agent.py` — 🔎 Review Agent
- [ ] Create `main.py` — orchestrator + MCP client
- [ ] Create `scheduler.py` — daily cron
- [ ] Write `README.md`

## Test Suite (100 Scenarios) ✅
- [x] [conftest.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py) — shared fixtures & mock data
- [x] [test_01_mcp_servers.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py) — 15 tests: MCP Tool Servers
- [x] [test_02_agent_units.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py) — 35 tests: Individual Agents
- [x] [test_03_agent_handoffs.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py) — 25 tests: Agent↔Agent Handoffs
- [x] [test_04_e2e_pipeline.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_04_e2e_pipeline.py) — 25 tests: Full E2E Pipeline

## Verification
- [ ] `pytest tests/ -v` — all 100 tests pass
- [ ] `python main.py --dry-run` — console output correct
- [ ] Manual verify Telegram + Google Chat messages
