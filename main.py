"""
YouTube Live Selling Account Scraper
Cào data các kênh YouTube đang livestream bán hàng
"""
import argparse
import sys
import logging

from core.youtube_live import YouTubeLiveScraper, create_driver
from utils.mongo_client import MongoClient
from config.config import settings


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Entry point chính."""
    parser = argparse.ArgumentParser(description="YouTube Live Selling Scraper")
    parser.add_argument(
        "--test", 
        action="store_true", 
        help="Chạy test mode với 1 keyword và giới hạn 5 videos"
    )
    parser.add_argument(
        "--keyword", 
        type=str, 
        help="Chỉ cào một keyword cụ thể"
    )
    parser.add_argument(
        "--get-subscribers", 
        action="store_true", 
        help="Lấy số subscribers (chậm hơn vì phải vào từng trang kênh)"
    )
    parser.add_argument(
        "--stats", 
        action="store_true", 
        help="Hiển thị thống kê từ MongoDB"
    )
    
    args = parser.parse_args()
    
    # Khởi tạo MongoDB client
    logger.info("Đang kết nối MongoDB...")
    mongo = MongoClient(
        connection_string=settings.DB_DATA_LAKE,
        db_name=settings.MONGO_DB,
        collection_name=settings.COLLECTION_NAME
    )
    
    # Nếu chỉ xem stats
    if args.stats:
        stats = mongo.get_stats()
        logger.info("\n📊 THỐNG KÊ DATABASE")
        logger.info(f"Tổng số channels: {stats['total']}")
        for kw, count in stats.get('by_keyword', {}).items():
            logger.info(f"  - {kw}: {count}")
        mongo.close()
        return
    
    # Khởi tạo driver
    logger.info(f"Đang khởi tạo Selenium driver ({settings.SELENIUM_TYPE})...")
    driver = create_driver(settings.SELENIUM_TYPE)
    
    try:
        # Khởi tạo scraper
        scraper = YouTubeLiveScraper(driver, mongo)
        
        if args.test:
            # Test mode: chỉ 1 keyword, giới hạn 5 videos
            logger.info("CHẠY TEST MODE")
            original_limit = settings.LIMIT
            settings.LIMIT = 5
            
            channels = scraper.scrape_keyword(
                keyword=settings.KEYWORDS[0],
                get_subscribers=args.get_subscribers
            )
            
            # Lưu vào MongoDB
            if channels:
                channel_dicts = [ch.to_dict() for ch in channels]
                mongo.insert_many_channels(channel_dicts)
                logger.info(f"Đã lưu {len(channels)} channels vào MongoDB")
            
            settings.LIMIT = original_limit
            
        elif args.keyword:
            # Chỉ cào một keyword
            logger.info(f"Cào keyword: {args.keyword}")
            channels = scraper.scrape_keyword(
                keyword=args.keyword,
                get_subscribers=args.get_subscribers
            )
            
            if channels:
                channel_dicts = [ch.to_dict() for ch in channels]
                mongo.insert_many_channels(channel_dicts)
                logger.info(f"Đã lưu {len(channels)} channels vào MongoDB")
                
        else:
            # Cào tất cả keywords
            logger.info("BẮT ĐẦU CÀO TẤT CẢ KEYWORDS")
            stats = scraper.scrape_all_keywords(
                get_subscribers=args.get_subscribers
            )
            logger.info(f"HOÀN THÀNH")
            
    except KeyboardInterrupt:
        logger.info("Đã dừng bởi người dùng")
    except Exception as e:
        logger.error(f"Lỗi: {e}")
        raise
    finally:
        # Cleanup
        logger.info("Đang dọn dẹp...")
        driver.quit()
        mongo.close()
        logger.info("Done!")


if __name__ == "__main__":
    main()
