# YouTube Live Scraper - Workflow & Code Explanation

## Workflow Tổng Quan

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐     ┌─────────────┐
│   main.py   │ ──► │ youtube_live │ ──► │ Extract Video   │ ──► │  MongoDB    │
│ (Entry)     │     │   .py        │     │ Info + Scroll   │     │  (Save)     │
└─────────────┘     └──────────────┘     └─────────────────┘     └─────────────┘
       │                   │                      │
       ▼                   ▼                      ▼
  ┌─────────┐        ┌──────────┐          ┌───────────┐
  │ config  │        │ helpers  │          │  channel  │
  │  .py    │        │  .py     │          │  .py      │
  └─────────┘        └──────────┘          └───────────┘
```

---

## 1. config/config.py - Cấu hình

```python
class Settings(BaseSettings):
    DB_DATA_LAKE: str = "mongodb://..."     # MongoDB connection
    MONGO_DB: str = "crawlerDL"             # Database name
    COLLECTION_NAME: str = "youtube_live_channels"
    
    KEYWORDS: list = [...]                  # Danh sách từ khóa tìm kiếm
    SCROLL_PAUSE_TIME: float = 2.0          # Thời gian chờ giữa mỗi lần scroll
    MAX_SCROLL_COUNT: int = 10              # Số lần scroll tối đa
```

**Chức năng**: Tập trung cấu hình, dễ thay đổi không cần sửa code logic.

---

## 2. models/channel.py - Data Model

```python
class YouTubeChannel(BaseModel):
    channel_name: str        # Tên kênh
    subscriber_count: int    # Số subscribers  
    live_view_count: int     # Số người xem live
    video_link: str          # Link video
    keyword: str             # Từ khóa tìm kiếm
    scraped_at: datetime     # Thời gian cào
    
    def to_dict(self) -> dict:
        # Chuyển sang dict để lưu MongoDB
```

**Chức năng**: Định nghĩa cấu trúc data chuẩn với validation tự động.

---

## 3. utils/helpers.py - Hàm tiện ích

```python
def parse_subscriber_count(text: str) -> int:
    # "1.5K subscribers" -> 1500
    # "100K subscribers" -> 100000
    # "1.2M subscribers" -> 1200000

def build_youtube_search_url(keyword: str) -> str:
    # Build URL với filter Live
```

---

## 4. utils/mongo_client.py - MongoDB Wrapper

```python
class MongoClient:
    def insert_many_channels(channels)      # Insert nhiều documents
    def get_existing_links(keyword) -> set  # Lấy links đã có (tránh duplicate)
    def get_stats() -> dict                 # Thống kê theo keyword
```

---

## 5. core/youtube_live.py - Logic Scraper Chính

```python
class YouTubeLiveScraper:
    def search_live(keyword):
        # Mở trang search YouTube với filter Live
    
    def scroll_to_load_more():
        # Scroll xuống để load lazy content
    
    def extract_video_info(element, keyword) -> YouTubeChannel:
        # Extract: title, link, channel name từ video element
    
    def scrape_keyword(keyword):
        # FLOW:
        # 1. Lấy existing links từ DB
        # 2. Mở trang search
        # 3. Loop: extract videos + scroll
        # 4. Return list channels
    
    def scrape_all_keywords():
        # Loop qua tất cả keywords, lưu vào MongoDB
```

---

## 6. main.py - Entry Point

```python
def main():
    # 1. Parse arguments
    # 2. Connect MongoDB
    # 3. Create Selenium driver
    # 4. Run scraper theo mode
    # 5. Cleanup
```

---

## Flow Chi Tiết Khi Chạy

```
python main.py --keyword "live bán hàng"

1. Connect MongoDB
2. Create Chrome driver
3. Open: youtube.com/results?search_query=live+bán+hàng&sp=EgJAAQ%3D%3D
4. Wait 3s for page load
5. Loop (max 10 lần):
   ├─ Find all ytd-video-renderer elements
   ├─ For each element:
   │   ├─ Extract title, link, channel name
   │   ├─ Skip if link already in DB
   │   └─ Add to list
   ├─ Scroll down to load more
   └─ Stop if no new videos
6. Insert all channels to MongoDB
7. Quit driver & close DB
```

---

## CSS Selectors Quan Trọng

| Element | Selector |
|---------|----------|
| Video container | `ytd-video-renderer` |
| Video title | `a#video-title` |
| Channel name | `ytd-channel-name a` |
| View count | `#metadata-line span` |
| Subscriber count | `#subscriber-count` |
