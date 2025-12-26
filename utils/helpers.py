import re
from typing import Optional


def parse_subscriber_count(text: str) -> Optional[int]:
    """
    Parse số subscribers từ text.
    
    Examples:
        - "1.5K subscribers" -> 1500
        - "100K subscribers" -> 100000
        - "1.2M subscribers" -> 1200000
        - "500 subscribers" -> 500
    """
    if not text:
        return None
    
    text = text.lower().strip()
    
    # Tìm pattern số + đơn vị (K, M, B)
    match = re.search(r'([\d.,]+)\s*([kmb])?', text)
    if not match:
        return None
    
    number_str = match.group(1).replace(',', '.')
    unit = match.group(2)
    
    try:
        number = float(number_str)
    except ValueError:
        return None
    
    multipliers = {
        'k': 1_000,
        'm': 1_000_000,
        'b': 1_000_000_000,
        None: 1
    }
    
    return int(number * multipliers.get(unit, 1))


def parse_view_count(text: str) -> Optional[int]:
    """
    Parse số view từ text.
    
    Examples:
        - "1.2K watching" -> 1200
        - "500 watching" -> 500
        - "10K người đang xem" -> 10000
    """
    return parse_subscriber_count(text)


def build_youtube_search_url(keyword: str) -> str:
    """
    Build URL tìm kiếm YouTube với filter livestream.
    
    Args:
        keyword: Từ khóa tìm kiếm
        
    Returns:
        URL tìm kiếm với filter Live
    """
    from urllib.parse import quote
    # sp=EgJAAQ%3D%3D là filter cho Live videos
    encoded_keyword = quote(keyword)
    return f"https://www.youtube.com/results?search_query={encoded_keyword}&sp=EgIQAg%253D%253D"
