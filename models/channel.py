from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class YouTubeChannel(BaseModel):
    """Model cho dữ liệu kênh YouTube livestream bán hàng."""
    
    channel_name: str = Field(..., description="Tên kênh YouTube")
    subscriber_count: Optional[int] = Field(None, description="Số lượng subscribers")
    view_count: Optional[int] = Field(None, description="Số lượt xem")
    channel_link: Optional[str] = Field(None, description="Link trang kênh")
    keyword: str = Field(..., description="Từ khóa tìm kiếm")
    bio: str = Field(..., description="Mô tả trong channel")
    scraped_at: datetime = Field(default_factory=datetime.now, description="Thời gian cào data")
    facebook_link: Optional[str] = Field(None, description="Link facebook")
    tiktok_link: Optional[str] = Field(None, description="Link tiktok")
    instagram_link: Optional[str] = Field(None, description="Link instagram")
    
    def to_dict(self) -> dict:
        """Chuyển đổi model sang dict để lưu MongoDB."""
        return {
            "channel_name": self.channel_name,
            "subscriber_count": self.subscriber_count,
            "view_count": self.view_count,
            "channel_link": self.channel_link,
            "keyword": self.keyword,
            "bio": self.bio,
            "scraped_at": self.scraped_at,
            "facebook_link": self.facebook_link,
            "tiktok_link": self.tiktok_link,
            "instagram_link": self.instagram_link,
        }
