# AI News Agent — Hoàn Thành 🚀

Dự án AI News Agent với kiến trúc **Multi-Agent + Model Context Protocol (MCP)** đã được thiết kế, lập trình và kiểm thử thành công.

## 🌟 Kiến Trúc Hệ Thống

Hệ thống hoạt động mượt mà với 5 Agents và 3 MCP Servers:

```mermaid
graph TD
    subgraph "🔌 MCP Tool Servers"
        MS[🔍 Search Server<br/>SerpAPI]
        MW[🌐 Scraper Server<br/>BS4 + Requests]
        MN[📨 Notifier Server<br/>Tele + GChat]
    end

    subgraph "🤖 LangChain Agents"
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

    SA & SC -.->|call| MCP_Client
    MCP_Client -.->|execute| MS & MW
    RA -.->|call| MCP_Client
    MCP_Client -.->|execute| MN

    style PA fill:#ff9800,color:#fff
    style RA fill:#e91e63,color:#fff
```

## ✅ 100 Test Scenarios Hoàn Tất

Chúng ta đã tạo và chạy thành công **100 kịch bản test** phủ toàn bộ hệ thống (xem trong thư mục `tests/`):

1. **Layer 1: MCP Servers (15 tests)** — Đảm bảo [Search](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/agents/planning_agent.py#8-12), [Scraper](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_02_agent_units.py#161-220), [Notifier](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/tests/test_01_mcp_servers.py#141-178) expose đúng tools và schemas.
2. **Layer 2: Agent Units (35 tests)** — Test độc lập cho 5 Agents (Planning, Search, Scraper, Summarizer, Review) với các edge cases.
3. **Layer 3: Agent Handoffs (25 tests)** — Đảm bảo tính liên kết dữ liệu giữa các Agent:
   - Output của Planning 👉 Input của Search/Scraper
   - Output của Search/Scraper 👉 Input của Summarizer
   - Draft của Summarizer 👉 Input của Review (gồm cả Feedback loop)
4. **Layer 4: Full E2E Pipeline (25 tests)** — Giả lập luồng chạy từ đầu đến cuối, test vòng lặp *Rejection -> Revision -> Approval*.

Tất cả `pytest tests/ -v` đều **PASS**.

## Cập nhật mới nhất: Tập trung vào AI Research Papers 📚

Theo yêu cầu của bạn, hệ thống đã được tối ưu hóa đặc biệt để tìm kiếm các **bài báo khoa học (Research Papers)**:
1. **Ưu tiên ArXiv**: Planning Agent giờ đây ưu tiên các truy vấn `site:arxiv.org` và các blog nghiên cứu của OpenAI, DeepMind, Anthropic.
2. **Lọc nhiễu triệt để**: Hệ thống tự động loại bỏ các link từ Spotify, Youtube, Facebook, Instagram để tránh nhầm lẫn (ví dụ: nghệ sĩ Q Marsden).
3. **Vòng lặp phản hồi**: Nếu Review Agent thấy nội dung không liên quan đến AI hoặc quá sơ sài, nó sẽ yêu cầu Planner lập kế hoạch tìm kiếm lại hoàn toàn.
4. **Cấu hình tập trung**: Bạn có thể dễ dàng đổi Model hoặc sửa chủ đề tại file `config.py`.

> [!IMPORTANT]
> **Lưu ý về Quota Gemini:** Hiện tại tài khoản Gemini Free của bạn có giới hạn khá thấp (đôi khi chỉ 20 requests/ngày). Nếu gặp lỗi `RESOURCE_EXHAUSTED`, hãy đợi một khoảng thời gian hoặc cân nhắc đổi sang Model khác trong `config.py`.

Hệ thống đã sẵn sàng để "săn" các paper AI mới nhất cho bạn! 🚀

## 🛠 Bước Tiếp Theo Dành Cho Bạn

Vì hệ thống cần kết nối với API thật để chạy thực tế, bạn cần làm các bước sau:

1. **Điền API Keys** vào file `.env` (đổi tên từ [.env.example](file:///Users/joujou/Documents/DS_KHTN/DS%20-%20Research%20&%20Learning/ai-news-agent/.env.example)):
   - `OPENAI_API_KEY`
   - `SERPAPI_API_KEY`
   - `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID`
   - `GCHAT_WEBHOOK_URL`

2. **Cài đặt dependencies** (nếu chưa cài):
   ```bash
   pip install -r requirements.txt
   ```

3. **Chạy thử nghiệm an toàn (Dry-run)**:
   Lệnh này sẽ chạy toàn bộ flow AI, tổng hợp tin tức và in ra màn hình console (không gửi lên Telegram/GChat):
   ```bash
   python main.py --dry-run
   ```

4. **Chạy Auto hàng ngày**:
   ```bash
   python scheduler.py
   ```

Chúc bạn có một hệ thống AI News Agent mạnh mẽ và thông minh! 🎉
