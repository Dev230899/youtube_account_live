# YouTube Live Selling Scraper

Tool cào data các kênh YouTube đang livestream bán hàng, lưu vào MongoDB.

## Cấu trúc dự án

```
youtube_account_live/
├── config/
│   └── config.py          # Cấu hình MongoDB, keywords, settings
├── core/
│   └── youtube_live.py    # Logic scraper chính
├── models/
│   └── channel.py         # Pydantic model
├── utils/
│   ├── helpers.py         # Parse subscriber/view count
│   └── mongo_client.py    # MongoDB wrapper
├── main.py                # Entry point
└── requirements.txt
```

## Cài đặt

```bash
pip install -r requirements.txt
```

## Cách sử dụng

```bash
# Test mode (1 keyword, giới hạn 5 videos)
python main.py --test

# Chạy với 1 keyword cụ thể
python main.py --keyword "live bán hàng"

# Chạy tất cả keywords (mặc định)
python main.py

# Lấy cả số subscribers (chậm hơn)
python main.py --get-subscribers

# Xem thống kê
python main.py --stats
```

## Data Schema

| Field | Type | Mô tả |
|-------|------|-------|
| `channel_name` | string | Tên kênh |
| `subscriber_count` | int | Số subscribers |
| `live_view_count` | int | Số người xem live |
| `video_link` | string | Link video |
| `channel_link` | string | Link kênh |
| `video_title` | string | Tiêu đề video |
| `keyword` | string | Từ khóa tìm kiếm |
| `scraped_at` | datetime | Thời gian cào |

## Keywords mặc định

Có thể chỉnh sửa trong `config/config.py`:

- `live bán hàng`
- `livestream bán hàng`
- `live sale`
- `phiên live`
- `live bán quần áo`
- `live bán mỹ phẩm`
