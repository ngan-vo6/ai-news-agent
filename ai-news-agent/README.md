# AI News Daily Agent System 🤖📰

Hệ thống Multi-Agent AI tự động tìm kiếm, đánh giá, tổng hợp tin tức AI hàng ngày và gửi qua Telegram / Google Chat. Xây dựng bằng **LangChain**, giao tiếp tools thông qua **Model Context Protocol (MCP)**.

## 🌟 Kiến Trúc (Architecture)

1. **🧠 Planning Agent**: Nhận ngày giờ, lên chiến lược search queries tối ưu.
2. **🔌 MCP Tool Servers**: Cung cấp các tools được chuẩn hóa (Search, Scrape, Notifier) tới Agents qua giao thức MCP (được giả lập nội bộ trong bản demo này bằng `FastMCP`).
3. **🔍 Search Agent**: Dùng `SerpAPI` query dữ liệu.
4. **🌐 Scraper Agent**: Crawl nội dung bài báo chi tiết.
5. **📝 Summarizer Agent**: Tổng hợp bản tin Markdown (GPT-4o-mini).
6. **🔎 Review Agent**: Đánh giá theo rubric. Nếu nội dung kém, bắt Summarizer viết lại (feedback loop tối đa 2 lần).
7. **⏰ Scheduler**: Tự động hóa bản tin vào 08:00 AM hàng ngày (APScheduler).

## 🚀 Hướng Dẫn Cài Đặt

### 1. Requirements
* Python 3.10+
* Các API Keys: OpenAI, SerpAPI, Telegram Bot (tùy chọn), Google Chat Webhook (tùy chọn)

### 2. Cài đặt Dependencies

```bash
git clone <repository_url>
cd ai-news-agent
pip install -r requirements.txt
```

### 3. Cấu hình Biến Môi Trường (.env)

Đổi tên file `.env.example` thành `.env` và điền thông tin:

```bash
cp .env.example .env
```

Nội dung `.env`:
```ini
OPENAI_API_KEY=sk-proj-xxx...
SERPAPI_API_KEY=xxx...
TELEGRAM_BOT_TOKEN=123...
TELEGRAM_CHAT_ID=-100...
GCHAT_WEBHOOK_URL=https://chat.googleapis.com/...
SCHEDULE_TIME=08:00
TIMEZONE=Asia/Ho_Chi_Minh
LANGUAGE=vi
MAX_QUERIES=5
```

## 💻 Sử Dụng

### 1. Kiểm tra luồng (Dry-run)
Chạy pipeline và in kết quả bản tin ra terminal (Không nhắn tin lên Group):

```bash
python main.py --dry-run
```

### 2. Chạy gửi tin luôn 1 lần (Manual Run)
Chạy pipeline và gửi kết quả lên các nền tảng chat:

```bash
python main.py
```

### 3. Khởi động Scheduler Background (Chạy Hàng Ngày)
Treo process này để tới đúng giờ (vd: 08:00) tự động chạy:

```bash
python scheduler.py
```

## 🧪 Testing

Project này setup sẵn **100 test scenarios** phủ toàn bộ Flow (Unit Test, E2E Test, MCP Tests, etc).

```bash
pip install -r requirements-test.txt
pytest tests/ -v
```
