from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class Tweet:
    author: str
    author_display: str
    content: str
    published_at: datetime  # UTC
    likes: int = 0
    retweets: int = 0
    replies: int = 0
    views: int = 0
    url: str = ""
    is_retweet: bool = False
    media_type: str = "none"  # "image" | "video" | "none"


@dataclass
class UserSummary:
    username: str
    display_name: str
    tweets: List[Tweet] = field(default_factory=list)
