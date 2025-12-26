from pymongo import MongoClient as PyMongoClient
from pymongo.collection import Collection
from typing import Optional, List
from datetime import datetime


class MongoClient:
    """MongoDB client wrapper cho YouTube Live Scraper."""
    
    def __init__(self, connection_string: str, db_name: str, collection_name: str):
        """
        Khởi tạo MongoDB client.
        
        Args:
            connection_string: MongoDB connection string
            db_name: Tên database
            collection_name: Tên collection
        """
        self.client = PyMongoClient(connection_string)
        self.db = self.client[db_name]
        self.collection: Collection = self.db[collection_name]
        
    def insert_channel(self, channel_data: dict) -> str:
        """
        Insert một channel vào collection.
        
        Args:
            channel_data: Dict chứa thông tin channel
            
        Returns:
            ID của document đã insert
        """
        result = self.collection.insert_one(channel_data)
        return str(result.inserted_id)
    
    def insert_many_channels(self, channels: List[dict]) -> List[str]:
        """
        Insert nhiều channels vào collection.
        
        Args:
            channels: List các dict chứa thông tin channels
            
        Returns:
            List ID của các documents đã insert
        """
        if not channels:
            return []
        result = self.collection.insert_many(channels)
        return [str(id) for id in result.inserted_ids]
    
    def get_existing_links(self, keyword: Optional[str] = None) -> set:
        """
        Lấy danh sách các video links đã có trong DB.
        
        Args:
            keyword: Lọc theo keyword (optional)
            
        Returns:
            Set các video links
        """
        query = {}
        if keyword:
            query["keyword"] = keyword
            
        cursor = self.collection.find(query, {"video_link": 1})
        return {doc["video_link"] for doc in cursor if "video_link" in doc}
    
    def count_by_keyword(self, keyword: str) -> int:
        """Đếm số lượng channels theo keyword."""
        return self.collection.count_documents({"keyword": keyword})
    
    def get_stats(self) -> dict:
        """Lấy thống kê tổng quan."""
        pipeline = [
            {
                "$group": {
                    "_id": "$keyword",
                    "count": {"$sum": 1}
                }
            }
        ]
        results = list(self.collection.aggregate(pipeline))
        total = sum(r["count"] for r in results)
        return {
            "total": total,
            "by_keyword": {r["_id"]: r["count"] for r in results}
        }
    
    def close(self):
        """Đóng kết nối MongoDB."""
        if self.client:
            self.client.close()
