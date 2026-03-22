# AI News Daily Agent System — Multi-Agent + MCP (LangChain)

Hệ thống **multi-agent + MCP** tự động tìm kiếm, đánh giá, tổng hợp tin tức AI hàng ngày và gửi qua Telegram / Google Chat. Sử dụng **Model Context Protocol (MCP)** để chuẩn hóa giao tiếp giữa agents và tools.

## User Review Required

> [!IMPORTANT]
> Cần chuẩn bị API keys:
> 1. **OpenAI API Key** — LLM cho các agents (GPT-4o-mini)
> 2. **SerpAPI Key** — Google Search (free: 100 searches/tháng)
> 3. **Telegram Bot Token + Chat ID** — tạo qua @BotFather
> 4. **Google Chat Webhook URL** — tạo trong Google Chat space

## Architecture — Multi-Agent + MCP

```mermaid
graph TD
    subgraph MCP_Servers["🔌 MCP Tool Servers (FastMCP)"]
        MS[🔍 Search Server<br/>SerpAPI tools]
        MW[🌐 Scraper Server<br/>Web scraping tools]
        MN[📨 Notifier Server<br/>Telegram + GChat tools]
    end

    subgraph LangChain_Agents["🤖 LangChain Agents"]
        PA[🧠 Planning Agent]
        SA[🔍 Search Agent]
        SC[🌐 Scraper Agent]
        SU[📝 Summarizer Agent]
        RA[🔎 Review Agent]
    end

    MCP_Client["🔗 MCP Client<br/>langchain-mcp-adapters"]

    A[⏰ Scheduler] --> PA
    PA -->|queries| SA
    PA -->|urls| SC
    SA & SC -->|results| SU
    SU -->|draft| RA
    RA -->|approved ✅| MN
    RA -->|feedback ❌| SU

    SA & SC ---|use tools via| MCP_Client
    MCP_Client ---|connect| MS & MW
    RA ---|notify via| MCP_Client
    MCP_Client ---|connect| MN

    style PA fill:#ff9800,color:#fff
    style RA fill:#e91e63,color:#fff
    style MCP_Client fill:#2196f3,color:#fff
```

### Tại sao MCP?

| Không có MCP | Có MCP |
|---|---|
| Tools hardcode trong mỗi agent | Tools tách riêng thành MCP servers, agents gọi qua protocol chuẩn |
| Thêm tool = sửa code agent | Thêm tool = thêm MCP server, không sửa agent |
| Khó tái sử dụng tools | Bất kỳ LLM app nào cũng dùng được MCP servers |
| Khó scale/test riêng lẻ | Mỗi server chạy độc lập, dễ test & deploy |

## Proposed Changes

### Project Structure

```
ai-news-agent/
├── .env.example
├── requirements.txt
├── config.py
├── mcp_servers/                   # 🔌 MCP Tool Servers
│   ├── __init__.py
│   ├── search_server.py           # SerpAPI search tools
│   ├── scraper_server.py          # Web scraping tools
│   └── notifier_server.py         # Telegram + GChat tools
├── agents/                        # 🤖 LangChain Agents
│   ├── __init__.py
│   ├── planning_agent.py          # 🧠 Planning Agent
│   ├── search_agent.py            # 🔍 Search Agent (action)
│   ├── scraper_agent.py           # 🌐 Scraper Agent (action)
│   ├── summarizer_agent.py        # 📝 Summarizer Agent
│   └── review_agent.py            # 🔎 Review Agent
├── notifiers/
│   ├── __init__.py
│   ├── telegram_notifier.py
│   └── gchat_notifier.py
├── main.py                        # Orchestrator + MCP Client
├── scheduler.py
└── README.md
```

---

### MCP Tool Servers (FastMCP)

#### [NEW] [search_server.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/mcp_servers/search_server.py)
- Dùng `FastMCP` để expose tools: [search_google(query, num_results)](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#53-61), [search_news(topic, days_back)](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#31-38)
- Bên trong gọi SerpAPI
- Agents gọi qua MCP protocol thay vì import trực tiếp

#### [NEW] [scraper_server.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/mcp_servers/scraper_server.py)
- Tools: [scrape_url(url)](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#107-121), [extract_article(url)](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#86-90)
- Dùng `BeautifulSoup` + [requests](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#246-252), có timeout & retry

#### [NEW] [notifier_server.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/mcp_servers/notifier_server.py)
- Tools: [send_telegram(message)](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#157-162), [send_gchat(message)](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#164-169)
- Để Review Agent có thể gọi notify sau khi approve

---

### LangChain Agents

#### [NEW] [planning_agent.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/agents/planning_agent.py)
- Phân tích trending topics → tạo search queries tối ưu
- Output: `{queries: [...], focus_areas: [...]}`

#### [NEW] [search_agent.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/agents/search_agent.py)
- Gọi MCP Search Server qua `langchain-mcp-adapters`
- Trả về `{title, snippet, link, source}`

#### [NEW] [scraper_agent.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/agents/scraper_agent.py)
- Gọi MCP Scraper Server để trích xuất nội dung bài báo

#### [NEW] [summarizer_agent.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/agents/summarizer_agent.py)
- `LLMChain` / LCEL → tạo bản tin Markdown tiếng Việt

#### [NEW] [review_agent.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/agents/review_agent.py)
- Đánh giá: Accuracy, Relevance, Source Quality, Completeness, Format
- Output: `{approved, score, feedback}` — nếu rejected → Summarizer revise (max 2 lần)

---

### Orchestrator

#### [NEW] [main.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/main.py)
- Khởi tạo `MultiServerMCPClient` kết nối tất cả MCP servers
- Pipeline: `Planning → Search → Scrape → Summarize → Review → Notify`
- CLI: `python main.py` (chạy 1 lần), `python main.py --schedule` (chạy hàng ngày)
- `--dry-run` flag để test không gửi message

#### [NEW] [scheduler.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/scheduler.py)
APScheduler CronTrigger, 8:00 AM Asia/Ho_Chi_Minh.

---

### Documentation

#### [NEW] [README.md](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/README.md)
Hướng dẫn setup, MCP servers, API keys, chạy thử, deploy.

## Verification Plan — 100 Test Scenarios

> Chạy toàn bộ: `pytest tests/ -v`

### Test Structure

```
tests/
├── conftest.py                  # Shared fixtures, mock data cho toàn pipeline
├── test_01_mcp_servers.py       # Layer 1: MCP Tool Servers (TC-001 → TC-015)
├── test_02_agent_units.py       # Layer 2: Individual Agent Units (TC-016 → TC-050)
├── test_03_agent_handoffs.py    # Layer 3: Agent↔Agent Handoffs (TC-051 → TC-075)
└── test_04_e2e_pipeline.py      # Layer 4: Full E2E Pipeline (TC-076 → TC-100)
```

---

### Layer 1 — MCP Tool Servers (15 tests)
[test_01_mcp_servers.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/tests/test_01_mcp_servers.py)

| ID | Test | Kiểm tra |
|----|------|----------|
| 001 | [search_server](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#258-265) registers [search_google](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#53-61) | Tool schema có [query](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#104-108), [num_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#63-70) |
| 002 | [search_server](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#258-265) registers [search_news](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#31-38) | Tool schema có [topic](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#91-96), `days_back` |
| 003 | [search_google](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#53-61) returns structured results | Output: `[{title, snippet, link, source, date}]` |
| 004 | [search_google](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#53-61) handles empty query | Raise `ValueError` |
| 005 | [search_google](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#53-61) respects [num_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#63-70) limit | [len(results) <= num_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#104-108) |
| 006 | [scraper_server](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#267-274) registers [scrape_url](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#107-121) | Tool registered |
| 007 | [scraper_server](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#267-274) registers [extract_article](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#86-90) | Tool registered |
| 008 | [scrape_url](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#107-121) returns content + metadata | Output: `{url, title, content, scraped_at, success}` |
| 009 | [scrape_url](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#107-121) handles timeout | `success=False`, [error](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#191-197) message |
| 010 | [scrape_url](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#107-121) handles HTTP 403/404/500 | `success=False` per status code |
| 011 | [notifier_server](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#276-283) registers [send_telegram](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#157-162) | Tool registered |
| 012 | [notifier_server](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#276-283) registers [send_gchat](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#164-169) | Tool registered |
| 013 | [send_telegram](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#157-162) returns `message_id` | Successful send |
| 014 | [send_gchat](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#164-169) returns HTTP 200 | Successful webhook POST |
| 015 | Notifier rejects missing credentials | `ValueError` on empty token |

---

### Layer 2 — Individual Agent Units (35 tests)
[test_02_agent_units.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/tests/test_02_agent_units.py)

#### 🧠 Planning Agent (TC-016 → TC-025)

| ID | Test | Input → Output |
|----|------|---------------|
| 016 | Accepts valid input schema | IN: `{date, default_topics, max_queries, language}` |
| 017 | Output has queries + focus_areas | OUT: `{queries: [...], focus_areas: [...]}` |
| 018 | Each query has required fields | `{query, priority, max_results}` |
| 019 | Priority values valid | `∈ {high, medium, low}` |
| 020 | [max_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#54-59) is positive int | `> 0` |
| 021 | Respects [max_queries](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#61-64) limit | [len(queries) <= max_queries](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#104-108) |
| 022 | Generates AI-relevant queries | Contains AI keywords |
| 023 | Includes date context | References 2026/March/today |
| 024 | Can include [urls_to_scrape](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#118-123) | Valid HTTP URLs |
| 025 | Handles empty topics fallback | Generates defaults |

#### 🔍 Search Agent (TC-026 → TC-032)

| ID | Test | Input → Output |
|----|------|---------------|
| 026 | Accepts Planning queries | IN: `queries[]` from Planning |
| 027 | Result schema correct | OUT: `[{title, snippet, link, source}]` |
| 028 | Links are valid URLs | [http(s)://...](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#123-135) |
| 029 | Deduplicates by link | Unique URLs only |
| 030 | Handles empty results | Returns `[]` |
| 031 | Respects [max_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#54-59) per query | [len() <= max_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#104-108) |
| 032 | Calls MCP [search_google](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#53-61) tool | MCP Client invoked |

#### 🌐 Scraper Agent (TC-033 → TC-039)

| ID | Test | Input → Output |
|----|------|---------------|
| 033 | Accepts URLs from upstream | IN: URLs from Planning + Search |
| 034 | Output has content + metadata | OUT: `{url, content, success, scraped_at}` |
| 035 | Successful scrape → non-empty content | `success=True` ↔ `content != null` |
| 036 | Failed scrape → error message | `success=False` ↔ [error](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#191-197) present |
| 037 | Handles mixed success/failure | Continues processing |
| 038 | Calls MCP [scrape_url](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#107-121) tool | MCP Client invoked |
| 039 | Respects timeout config | Timeout > 0 |

#### 📝 Summarizer Agent (TC-040 → TC-047)

| ID | Test | Input → Output |
|----|------|---------------|
| 040 | Accepts combined search + scrape | IN: `{search_results, scraped_content, language, date}` |
| 041 | Output schema correct | OUT: `{title, content, sources, article_count, language}` |
| 042 | Content is valid Markdown | Has `#` headers and `[](url)` links |
| 043 | [sources](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_04_e2e_pipeline.py#199-206) count = [article_count](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#251-254) | Consistent |
| 044 | Each source has URL | Valid HTTP URL |
| 045 | Respects language setting | `language == "vi"` |
| 046 | Handles empty input | "No news" message |
| 047 | Content includes date | Date in title/content |

#### 🔎 Review Agent (TC-048 → TC-050)

| ID | Test | Input → Output |
|----|------|---------------|
| 048 | Accepts summary draft | IN: `{title, content, sources}` |
| 049 | Approved output schema | OUT: `{approved: true, score, feedback, scores}` |
| 050 | Rejected output schema | OUT: `{approved: false, score < 7, feedback}` |

---

### Layer 3 — Agent↔Agent Handoffs (25 tests)
[test_03_agent_handoffs.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py)

> Kiểm tra **output agent A = valid input agent B** theo architecture flow.

#### ⏰ Scheduler → 🧠 Planning (TC-051 → TC-054)

| ID | Kiểm tra |
|----|----------|
| 051 | Scheduler cung cấp [date](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/conftest.py#17-21) string |
| 052 | Scheduler cung cấp `default_topics` list |
| 053 | Scheduler cung cấp [max_queries](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#61-64), [language](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#263-266) |
| 054 | Planning Agent parse được tất cả fields |

#### 🧠 Planning → 🔍 Search (TC-055 → TC-060)

| ID | Kiểm tra |
|----|----------|
| 055 | [queries](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#61-64) field non-empty |
| 056 | Mỗi [query](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#104-108) là string non-empty |
| 057 | [max_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#54-59) map sang [num_results](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#63-70) param |
| 058 | Search nhận tất cả queries (mọi priority) |
| 059 | [focus_areas](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#97-102) là context tùy chọn |
| 060 | Query length < 256 chars (SerpAPI limit) |

#### 🧠 Planning → 🌐 Scraper (TC-061 → TC-064)

| ID | Kiểm tra |
|----|----------|
| 061 | [urls_to_scrape](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_03_agent_handoffs.py#118-123) là valid HTTP URLs |
| 062 | Scraper cũng nhận URLs từ Search results |
| 063 | Combined URLs được dedup |
| 064 | Scraper hoạt động khi Planning không có URLs |

#### 🔍+🌐 → 📝 Summarizer (TC-065 → TC-069)

| ID | Kiểm tra |
|----|----------|
| 065 | Search results format khớp Summarizer input |
| 066 | Scraped content format khớp Summarizer input |
| 067 | Summarizer nhận cả 2 nguồn dữ liệu |
| 068 | Summarizer correlate theo URL |
| 069 | Summarizer hoạt động chỉ với search (no scrape) |

#### 📝 → 🔎 Review (TC-070 → TC-075)

| ID | Kiểm tra |
|----|----------|
| 070 | Summary có đủ fields Review cần |
| 071 | Content non-empty |
| 072 | Sources có URLs để verify |
| 073 | `approved=True` → trigger Notify |
| 074 | `approved=False` → trigger Summarizer revision |
| 075 | Feedback đủ cụ thể để Summarizer sửa |

---

### Layer 4 — Full E2E Pipeline (25 tests)
[test_04_e2e_pipeline.py](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20%26%20Learning/ai-news-agent/tests/test_04_e2e_pipeline.py)

#### ✅ Happy Path (TC-076 → TC-082)

| ID | Test |
|----|------|
| 076 | Full pipeline: Scheduler → ... → Notify thành công |
| 077 | Không có schema mismatch giữa các agents |
| 078 | URLs preserved từ Search đến Summary cuối |
| 079 | Pipeline chạy với 1 article duy nhất |
| 080 | Pipeline chạy với 20+ articles |
| 081 | Cả Telegram và Google Chat nhận cùng content |
| 082 | Pipeline tracking execution time |

#### 🔄 Review Feedback Loop (TC-083 → TC-089)

| ID | Test |
|----|------|
| 083 | Rejection lần 1 → Summarizer revise |
| 084 | Revision address specific feedback |
| 085 | Cho phép tối đa 2 lần revision |
| 086 | Max retries enforced → force proceed |
| 087 | Feedback chỉ ra cụ thể areas cần improve |
| 088 | Approved sau revision → trigger Notify |
| 089 | Revision giữ nguyên sources gốc |

#### ❌ Error Propagation (TC-090 → TC-095)

| ID | Test |
|----|------|
| 090 | Planning failure → stop pipeline |
| 091 | All searches fail → "no news" output |
| 092 | All scrapes fail → fallback snippets |
| 093 | Telegram fail → GChat vẫn gửi |
| 094 | GChat fail → Telegram vẫn gửi |
| 095 | MCP server connection failure → clear error |

#### 🔌 MCP + ⏰ Scheduler (TC-096 → TC-100)

| ID | Test |
|----|------|
| 096 | MCP Client connect cả 3 servers |
| 097 | MCP Client cleanup sau pipeline |
| 098 | MCP tools loaded trước khi agents chạy |
| 099 | Scheduler trigger đúng 08:00 Asia/Ho_Chi_Minh |
| 100 | Scheduler chạy complete pipeline/job |

---

### Manual Verification
1. Chạy `python main.py --dry-run` → kiểm tra output console
2. Cấu hình `.env` với real API keys → verify Telegram & Google Chat messages
3. Test scheduler với thời gian gần → xác nhận auto-trigger
