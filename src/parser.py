import logging
from datetime import datetime, timezone, timedelta
from typing import List

from src.models import Tweet

logger = logging.getLogger(__name__)


def parse_raw_tweets(raw_tweets: List[dict], default_author: str) -> List[Tweet]:
    """将 scraper 返回的原始字典列表转换为 Tweet 对象"""
    tweets = []
    for raw in raw_tweets:
        try:
            published_at = None
            if raw.get("datetime_str"):
                published_at = datetime.fromisoformat(
                    raw["datetime_str"].replace("Z", "+00:00")
                )

            tweet = Tweet(
                author=raw.get("author", default_author),
                author_display=raw.get("author_display", ""),
                content=raw.get("content", ""),
                published_at=published_at or datetime.now(timezone.utc),
                likes=raw.get("likes", 0),
                retweets=raw.get("retweets", 0),
                replies=raw.get("replies", 0),
                views=raw.get("views", 0),
                url=raw.get("url", ""),
                is_retweet=raw.get("is_retweet", False),
                media_type=raw.get("media_type", "none"),
            )
            tweets.append(tweet)
        except Exception as e:
            logger.debug(f"解析推文失败: {e}")
            continue
    return tweets


def filter_recent(tweets: List[Tweet], hours: int = 24) -> List[Tweet]:
    """过滤出最近 N 小时内的推文"""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    recent = [t for t in tweets if t.published_at and t.published_at >= cutoff]
    return sorted(recent, key=lambda t: t.published_at, reverse=True)
