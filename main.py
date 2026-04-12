#!/usr/bin/env python3
"""
X 动态自动抓取 - 主入口
每天定时运行，抓取关注用户最近 24 小时的推文，生成 Markdown 摘要。
"""
import logging
import os
import sys
import time
import random
import functools

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from src.config import load_config
from src.auth import load_context, verify_login, save_cookies, handle_expired_login
from src.scraper import get_following_list, get_user_tweets, random_delay
from src.parser import parse_raw_tweets, filter_recent
from src.renderer import render_markdown
from src.models import UserSummary

# 项目根目录
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))


def retry(max_attempts=3, backoff_base=5):
    """指数退避重试装饰器"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts:
                        raise
                    wait = backoff_base * (2 ** (attempt - 1)) + random.random() * 2
                    logging.warning(
                        f"{func.__name__} 失败 (尝试 {attempt}/{max_attempts}): {e}，"
                        f"{wait:.1f}s 后重试"
                    )
                    time.sleep(wait)
        return wrapper
    return decorator


def setup_logging(log_dir: str):
    """配置日志"""
    os.makedirs(log_dir, exist_ok=True)
    from datetime import datetime, timezone, timedelta

    cst = timezone(timedelta(hours=8))
    date_str = datetime.now(cst).strftime("%Y-%m-%d")
    log_file = os.path.join(log_dir, f"{date_str}.log")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main():
    config = load_config(os.path.join(ROOT_DIR, "config", "settings.yaml"))

    # 路径转绝对路径
    cookies_path = os.path.join(ROOT_DIR, config["cookies_path"])
    output_dir = os.path.join(ROOT_DIR, config["output_dir"])
    log_dir = os.path.join(ROOT_DIR, config["log_dir"])

    setup_logging(log_dir)
    logger = logging.getLogger("main")
    logger.info("=" * 50)
    logger.info("X 动态抓取启动")

    x_username = config.get("x_username", "")
    if not x_username:
        logger.error("请在 config/settings.yaml 中设置 x_username")
        sys.exit(1)

    start_time = time.time()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config["headless"])
        try:
            context = load_context(browser, cookies_path)

            # 应用 stealth
            stealth = Stealth()
            page = context.new_page()
            stealth.apply_stealth(page)

            # 验证登录态
            if not verify_login(page):
                handle_expired_login(cookies_path)

            # 获取关注列表
            logger.info(f"获取 @{x_username} 的关注列表...")
            following = _get_following_with_retry(
                page, x_username, config["max_following_to_fetch"], config
            )

            if not following:
                logger.warning("未获取到任何关注用户")
                return

            logger.info(f"开始抓取 {len(following)} 位用户的推文...")

            # 逐个抓取用户推文
            summaries = []
            for i, user in enumerate(following):
                logger.info(f"[{i+1}/{len(following)}] 抓取 @{user}...")

                try:
                    raw_tweets = _get_tweets_with_retry(page, user, config)
                    tweets = parse_raw_tweets(raw_tweets, user)
                    tweets = filter_recent(tweets, hours=24)

                    display_name = ""
                    if tweets:
                        display_name = tweets[0].author_display

                    summaries.append(
                        UserSummary(
                            username=user,
                            display_name=display_name,
                            tweets=tweets,
                        )
                    )
                    logger.info(f"  @{user}: {len(tweets)} 条推文（24h 内）")
                except Exception as e:
                    logger.error(f"  @{user} 抓取失败: {e}")
                    summaries.append(UserSummary(username=user, display_name="", tweets=[]))

                # 用户间随机延迟
                if i < len(following) - 1:
                    delay_range = config["delay_between_users"]
                    random_delay(delay_range[0], delay_range[1])

            # 保存 cookies（可能已更新）
            save_cookies(context, cookies_path)
        finally:
            browser.close()

    # 生成 Markdown
    filepath = render_markdown(summaries, output_dir)

    elapsed = time.time() - start_time
    total_tweets = sum(len(s.tweets) for s in summaries)
    logger.info(f"完成！共抓取 {len(summaries)} 位用户，{total_tweets} 条推文")
    logger.info(f"摘要文件: {filepath}")
    logger.info(f"耗时: {elapsed:.1f}s")


@retry(max_attempts=3, backoff_base=5)
def _get_following_with_retry(page, username, max_count, config):
    return get_following_list(page, username, max_count)


@retry(max_attempts=2, backoff_base=3)
def _get_tweets_with_retry(page, user, config):
    return get_user_tweets(
        page,
        user,
        max_scrolls=config["max_scroll_per_user"],
        scroll_pause=config["scroll_pause_sec"],
    )


if __name__ == "__main__":
    main()
