from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # mongo
    # mongo connection
    DB_DATA_LAKE: str = (
        ""
    )
    MONGO_DB: str = "crawlerDL"
    COLLECTION_NAME: str = "youtube_live_channels"

    # selenium crawler infor
    SELENIUM_TYPE: str = "LOCAL"  # "GRID" | "LOCAL"
    SELENIUM_GRID_URL: str = "https://selenium-grid.chanchuachin.online/wd/hub"

    # default crawler infor
    LIMIT: bool | int = (
        False  # giới hạn số lượng url crawl, đặt False để không giới hạn
    )
    
    # YouTube search keywords
    KEYWORDS: list = [
        "live bán hàng",
        "livestream bán hàng",
        "live sale",
        "xả hàng"
    ]
    
    # Scraper settings
    SCROLL_PAUSE_TIME: float = 2.0  # Thời gian chờ giữa các lần scroll
    MAX_SCROLL_COUNT: int = 10  # Số lần scroll tối đa mỗi keyword
    PAGE_LOAD_TIMEOUT: int = 30  # Timeout load trang (seconds)

    class Config:
        env_file = ".env", "/configMaps/tmt-env/.env"
        env_file_encoding = "utf-8"


settings = Settings()
