from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import logging
from typing import List, Optional, Set
from datetime import datetime

from models.channel import YouTubeChannel
from utils.helpers import parse_subscriber_count, parse_view_count, build_youtube_search_url
from utils.mongo_client import MongoClient
from config.config import settings


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class YouTubeLiveScraper:
    """Scraper cho YouTube livestream bán hàng."""
    
    def __init__(self, driver: WebDriver, mongo_client: MongoClient):
        """
        Khởi tạo scraper.
        
        Args:
            driver: Selenium WebDriver instance
            mongo_client: MongoDB client instance
        """
        self.driver = driver
        self.mongo = mongo_client
        self.scraped_links: Set[str] = set()
        
    def search_live(self, keyword: str) -> None:
        """
        Tìm kiếm livestream theo keyword.
        
        Args:
            keyword: Từ khóa tìm kiếm
        """
        url = build_youtube_search_url(keyword)
        logger.info(f"Đang tìm kiếm: {keyword}")
        logger.info(f"URL: {url}")
        
        self.driver.get(url)
        time.sleep(3)  # Đợi trang load
        
    def scroll_to_load_more(self) -> int:
        """
        Scroll xuống để load thêm kết quả.
        
        Returns:
            Số lượng video elements hiện tại
        """
        # Lấy chiều cao trang trước khi scroll
        last_height = self.driver.execute_script("return document.documentElement.scrollHeight")
        
        # Scroll xuống cuối trang
        self.driver.execute_script("window.scrollTo(0, document.documentElement.scrollHeight);")
        time.sleep(settings.SCROLL_PAUSE_TIME)
        
        # Lấy chiều cao mới
        new_height = self.driver.execute_script("return document.documentElement.scrollHeight")
        
        # Đếm số video hiện tại
        videos = self.driver.find_elements(By.CSS_SELECTOR, "ytd-video-renderer")
        
        return len(videos)
    
    def extract_video_info(self, element, keyword: str) -> Optional[YouTubeChannel]:
        """
        Trích xuất thông tin từ một video element.
        
        Args:
            element: Selenium WebElement của video
            keyword: Từ khóa đang tìm kiếm
            
        Returns:
            YouTubeChannel object hoặc None nếu lỗi
        """
        try:
            # Lấy link video
            video_link_elem = element.find_element(By.CSS_SELECTOR, "a#video-title")
            video_link = video_link_elem.get_attribute("href")
            video_title = video_link_elem.get_attribute("title") or video_link_elem.text
            
            # Skip nếu đã scrape
            if video_link in self.scraped_links:
                return None
                
            # Lấy tên kênh và link kênh
            channel_elem = element.find_element(By.CSS_SELECTOR, "ytd-channel-name a")
            channel_name = channel_elem.text
            channel_link = channel_elem.get_attribute("href")
            
            # Lấy số view live (nếu có)
            view_count = None
            try:
                # Thử tìm badge "LIVE" và số view
                metadata_line = element.find_element(By.CSS_SELECTOR, "#metadata-line")
                metadata_text = metadata_line.text
                view_count = parse_view_count(metadata_text)
            except NoSuchElementException:
                pass
            
            # Lấy số subscriber (nếu có)
            subscriber_count = None
            try:
                # Thử tìm số subscriber
                subscriber_elem = element.find_element(By.CSS_SELECTOR, "#subscriber-count")
                subscriber_count = parse_subscriber_count(subscriber_elem.text)
            except NoSuchElementException:
                pass
            
            # Tạo object
            channel = YouTubeChannel(
                channel_name=channel_name,
                channel_link=channel_link,
                video_link=video_link,
                video_title=video_title,
                live_view_count=live_view_count,
                keyword=keyword,
                scraped_at=datetime.now()
            )
            
            self.scraped_links.add(video_link)
            return channel
            
        except NoSuchElementException as e:
            logger.warning(f"Không tìm thấy element: {e}")
            return None
        except Exception as e:
            logger.error(f"Lỗi khi extract video info: {e}")
            return None
    
    def get_channel_subscribers(self, channel_url: str) -> Optional[int]:
        """
        Lấy số subscribers của một kênh.
        
        Args:
            channel_url: URL trang kênh
            
        Returns:
            Số subscribers hoặc None
        """
        try:
            # Mở tab mới
            original_window = self.driver.current_window_handle
            self.driver.execute_script("window.open('');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            
            # Truy cập trang kênh
            self.driver.get(channel_url)
            time.sleep(2)
            
            # Tìm số subscribers
            subscriber_count = None
            try:
                # Selector cho số subscribers
                sub_elem = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#subscriber-count"))
                )
                subscriber_count = parse_subscriber_count(sub_elem.text)
            except TimeoutException:
                # Thử selector khác
                try:
                    sub_elem = self.driver.find_element(By.CSS_SELECTOR, "yt-formatted-string#subscriber-count")
                    subscriber_count = parse_subscriber_count(sub_elem.text)
                except NoSuchElementException:
                    pass
            
            # Đóng tab và quay lại tab cũ
            self.driver.close()
            self.driver.switch_to.window(original_window)
            
            return subscriber_count
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy subscribers: {e}")
            # Đảm bảo quay lại tab cũ
            try:
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
            except:
                pass
            return None
    
    def scrape_keyword(self, keyword: str, get_subscribers: bool = False) -> List[YouTubeChannel]:
        """
        Cào tất cả livestream với một keyword.
        
        Args:
            keyword: Từ khóa tìm kiếm
            get_subscribers: Có lấy số subscribers không (chậm hơn)
            
        Returns:
            List các YouTubeChannel đã cào
        """
        # Lấy các links đã có trong DB
        existing_links = self.mongo.get_existing_links(keyword)
        self.scraped_links.update(existing_links)
        logger.info(f"Đã có {len(existing_links)} links trong DB cho keyword: {keyword}")
        
        # Tìm kiếm
        self.search_live(keyword)
        
        channels: List[YouTubeChannel] = []
        scroll_count = 0
        last_count = 0
        
        while scroll_count < settings.MAX_SCROLL_COUNT:
            # Lấy tất cả video elements
            video_elements = self.driver.find_elements(By.CSS_SELECTOR, "ytd-video-renderer")
            current_count = len(video_elements)
            
            logger.info(f"Tìm thấy {current_count} videos (scroll {scroll_count + 1})")
            
            # Extract thông tin từ các video mới
            for element in video_elements:
                channel = self.extract_video_info(element, keyword)
                if channel:
                    # Lấy subscribers nếu cần
                    if get_subscribers and channel.channel_link:
                        channel.subscriber_count = self.get_channel_subscribers(channel.channel_link)
                    
                    channels.append(channel)
                    logger.info(f"  + {channel.channel_name}: {channel.video_title}")
                    
                    # Kiểm tra giới hạn
                    if settings.LIMIT and len(channels) >= settings.LIMIT:
                        logger.info(f"Đạt giới hạn {settings.LIMIT} channels")
                        break
            
            # Kiểm tra giới hạn
            if settings.LIMIT and len(channels) >= settings.LIMIT:
                break
                
            # Scroll để load thêm
            current_count = self.scroll_to_load_more()
            
            # Nếu không có video mới thì dừng
            if current_count == last_count:
                logger.info("Không còn video mới")
                break
                
            last_count = current_count
            scroll_count += 1
        
        return channels
    
    def scrape_all_keywords(self, get_subscribers: bool = False) -> dict:
        """
        Cào tất cả keywords từ config.
        
        Args:
            get_subscribers: Có lấy số subscribers không
            
        Returns:
            Dict thống kê số channels theo keyword
        """
        stats = {}
        all_channels: List[YouTubeChannel] = []
        
        for keyword in settings.KEYWORDS:
            logger.info(f"\n{'='*50}")
            logger.info(f"Bắt đầu keyword: {keyword}")
            logger.info(f"{'='*50}")
            
            channels = self.scrape_keyword(keyword, get_subscribers)
            
            # Lưu vào MongoDB
            if channels:
                channel_dicts = [ch.to_dict() for ch in channels]
                inserted_ids = self.mongo.insert_many_channels(channel_dicts)
                logger.info(f"Đã lưu {len(inserted_ids)} channels vào MongoDB")
            
            stats[keyword] = len(channels)
            all_channels.extend(channels)
            
            # Nghỉ giữa các keywords
            time.sleep(2)
        
        logger.info(f"\n{'='*50}")
        logger.info("TỔNG KẾT")
        logger.info(f"{'='*50}")
        for kw, count in stats.items():
            logger.info(f"  {kw}: {count} channels")
        logger.info(f"  TỔNG: {len(all_channels)} channels")
        
        return stats


def create_driver(selenium_type: str = "LOCAL") -> WebDriver:
    """
    Tạo Selenium WebDriver.
    
    Args:
        selenium_type: "LOCAL" hoặc "GRID"
        
    Returns:
        WebDriver instance
    """
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_argument("--lang=vi-VN")
    
    # Thêm các options để tránh bị detect
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    if selenium_type == "GRID":
        driver = webdriver.Remote(
            command_executor=settings.SELENIUM_GRID_URL,
            options=options
        )
    else:
        driver = webdriver.Chrome(options=options)
    
    # Set timeouts
    driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
    driver.implicitly_wait(10)
    
    return driver
