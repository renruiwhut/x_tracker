import logging
import random
import time
from datetime import datetime, timezone
from typing import List, Optional

from playwright.sync_api import Page

from src import selectors
from src.models import Tweet

logger = logging.getLogger(__name__)


def random_delay(low: float, high: float):
    """随机延迟，模拟人类操作"""
    delay = random.uniform(low, high)
    time.sleep(delay)


def scroll_page(page: Page, max_scrolls: int = 5, pause_sec: float = 3.0) -> None:
    """滚动页面加载更多内容"""
    previous_height = 0
    for i in range(max_scrolls):
        current_height = page.evaluate("document.body.scrollHeight")
        if current_height == previous_height and i > 0:
            logger.debug(f"滚动 {i} 次后无新内容，停止")
            break
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(int(pause_sec * 1000 + random.random() * 2000))
        previous_height = current_height


def get_following_list(page: Page, username: str, max_count: int = 50) -> List[str]:
    """获取用户的关注列表"""
    url = f"https://x.com/{username}/following"
    logger.info(f"获取关注列表: {url}")

    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3000)

    following = []
    scroll_count = 0
    max_scrolls = 15  # following 页面可能需要更多滚动

    while len(following) < max_count and scroll_count < max_scrolls:
        # 提取当前页面上的用户
        cells = page.locator(selectors.USER_CELL_LINK).all()
        for cell in cells:
            href = cell.get_attribute("href")
            if href and href.startswith("/"):
                uname = href.strip("/").split("/")[0]
                if uname and uname not in following and uname != username:
                    following.append(uname)

        if len(following) >= max_count:
            break

        # 滚动加载更多
        prev_count = len(following)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(int(3000 + random.random() * 2000))
        scroll_count += 1

        # 检查是否还有新用户加载
        new_cells = page.locator(selectors.USER_CELL_LINK).all()
        new_count = 0
        for cell in new_cells:
            href = cell.get_attribute("href")
            if href and href.startswith("/"):
                uname = href.strip("/").split("/")[0]
                if uname and uname not in following and uname != username:
                    new_count += 1

        if new_count == 0 and scroll_count > 2:
            logger.info(f"关注列表加载完毕，共 {len(following)} 人")
            break

    following = following[:max_count]
    logger.info(f"获取到 {len(following)} 个关注用户")
    return following


def get_user_tweets(
    page: Page,
    username: str,
    max_scrolls: int = 5,
    scroll_pause: float = 3.0,
    cutoff_hours: int = 24,
) -> List[dict]:
    """
    抓取用户主页的推文原始数据（DOM 元素信息）。
    返回原始字典列表，由 parser 模块进一步解析。
    """
    url = f"https://x.com/{username}"
    logger.info(f"抓取用户推文: {url}")

    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3000)

    # 检查选择器是否有效
    selector_status = selectors.validate_selectors(page)
    if not selector_status.get("TWEET_ARTICLE"):
        logger.warning(f"@{username} 页面上未检测到推文选择器，可能选择器已失效或无推文")
        return []

    cutoff_time = datetime.now(timezone.utc).timestamp() - cutoff_hours * 3600
    raw_tweets = []
    seen_urls = set()

    for scroll_i in range(max_scrolls + 1):  # +1 因为第一次不需要滚动
        articles = page.locator(selectors.TWEET_ARTICLE).all()

        found_old_tweet = False
        for article in articles:
            try:
                tweet_data = _extract_tweet_raw(article, username)
                if not tweet_data:
                    continue

                # 去重（用 URL 或 内容+时间 作为 key）
                dedup_key = tweet_data["url"] or f"{tweet_data['content'][:80]}_{tweet_data.get('datetime_str', '')}"
                if dedup_key in seen_urls:
                    continue
                seen_urls.add(dedup_key)

                # 检查时间，如果超过24h就提前终止
                if tweet_data.get("timestamp"):
                    tweet_ts = tweet_data["timestamp"]
                    if tweet_ts < cutoff_time:
                        found_old_tweet = True
                        continue

                raw_tweets.append(tweet_data)
            except Exception as e:
                logger.debug(f"解析推文元素失败: {e}")
                continue

        if found_old_tweet:
            logger.info(f"@{username}: 检测到超过 {cutoff_hours}h 的推文，停止滚动")
            break

        if scroll_i < max_scrolls:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(int(scroll_pause * 1000 + random.random() * 2000))

    logger.info(f"@{username}: 抓取到 {len(raw_tweets)} 条推文（{cutoff_hours}h 内）")
    return raw_tweets


def _extract_tweet_raw(article, username: str) -> Optional[dict]:
    """从单个 article 元素提取原始推文数据"""
    data = {"author": username, "author_display": ""}

    # 提取推文文本
    text_el = article.locator(selectors.TWEET_TEXT).first
    if text_el.count() > 0:
        data["content"] = text_el.inner_text()
    else:
        data["content"] = ""

    # 提取时间
    time_el = article.locator(selectors.TWEET_TIME).first
    if time_el.count() > 0:
        dt_str = time_el.get_attribute("datetime")
        data["datetime_str"] = dt_str
        if dt_str:
            try:
                dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                data["timestamp"] = dt.timestamp()
            except ValueError:
                data["timestamp"] = None

        # 提取推文链接（time 元素通常在 <a> 内）
        parent_a = time_el.locator("xpath=ancestor::a").first
        if parent_a.count() > 0:
            href = parent_a.get_attribute("href")
            if href:
                data["url"] = f"https://x.com{href}" if href.startswith("/") else href
            else:
                data["url"] = ""
        else:
            data["url"] = ""
    else:
        data["datetime_str"] = None
        data["timestamp"] = None
        data["url"] = ""

    # 提取用户显示名
    name_el = article.locator(selectors.TWEET_USER_NAME).first
    if name_el.count() > 0:
        # 通常第一个 span 是显示名，第二个是 @username
        spans = name_el.locator("span").all()
        if spans:
            data["author_display"] = spans[0].inner_text()
        # 检查实际作者（可能是转推）
        links = name_el.locator("a[role='link']").all()
        if links:
            href = links[0].get_attribute("href")
            if href:
                actual_author = href.strip("/").split("/")[0]
                if actual_author.lower() != username.lower():
                    data["is_retweet"] = True
                    data["author"] = actual_author

    if "is_retweet" not in data:
        data["is_retweet"] = False

    # 提取互动数据
    data["likes"] = _extract_metric(article, selectors.TWEET_LIKE)
    data["retweets"] = _extract_metric(article, selectors.TWEET_RETWEET)
    data["replies"] = _extract_metric(article, selectors.TWEET_REPLY)
    data["views"] = 0  # views 选择器不稳定，暂不提取

    # 媒体类型
    if article.locator(selectors.TWEET_MEDIA_VIDEO).count() > 0:
        data["media_type"] = "video"
    elif article.locator(selectors.TWEET_MEDIA_IMAGE).count() > 0:
        data["media_type"] = "image"
    else:
        data["media_type"] = "none"

    return data


def _extract_metric(article, selector: str) -> int:
    """提取互动数字（点赞、转发等）"""
    try:
        el = article.locator(selector).first
        if el.count() > 0:
            text = el.inner_text().strip()
            if not text:
                return 0
            return _parse_metric_text(text)
    except Exception:
        pass
    return 0


def _parse_metric_text(text: str) -> int:
    """解析 '1.2K', '3.5M' 等格式的数字"""
    text = text.strip().replace(",", "")
    if not text:
        return 0
    multiplier = 1
    if text.upper().endswith("K"):
        multiplier = 1000
        text = text[:-1]
    elif text.upper().endswith("M"):
        multiplier = 1_000_000
        text = text[:-1]
    elif text.upper().endswith("B"):
        multiplier = 1_000_000_000
        text = text[:-1]
    try:
        return int(float(text) * multiplier)
    except ValueError:
        return 0
