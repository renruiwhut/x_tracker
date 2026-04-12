import logging
import os
import shlex
import subprocess

from playwright.sync_api import Browser, BrowserContext, Page

from src import selectors

logger = logging.getLogger(__name__)


def send_macos_notification(title: str, message: str):
    """通过 macOS 通知中心发送告警"""
    try:
        safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
        safe_message = message.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.run(
            [
                "osascript",
                "-e",
                f'display notification "{safe_message}" with title "{safe_title}"',
            ],
            check=True,
            capture_output=True,
        )
    except Exception as e:
        logger.warning(f"发送 macOS 通知失败: {e}")


def load_context(browser: Browser, cookies_path: str) -> BrowserContext:
    """从 cookies 文件恢复浏览器上下文"""
    if os.path.exists(cookies_path):
        logger.info(f"从 {cookies_path} 加载登录态")
        context = browser.new_context(
            storage_state=cookies_path,
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
    else:
        logger.warning(f"未找到 cookies 文件: {cookies_path}，创建空上下文")
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
    return context


def verify_login(page: Page) -> bool:
    """验证登录态是否有效，返回 True 表示已登录"""
    logger.info("验证登录态...")
    page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(3000)

    # 检查是否被重定向到登录页
    current_url = page.url
    if "/login" in current_url or "/i/flow/login" in current_url:
        logger.warning("登录态已过期（被重定向到登录页）")
        return False

    # 检查是否能看到主时间线
    try:
        page.wait_for_selector(selectors.HOME_TIMELINE, timeout=10000)
        logger.info("登录态有效")
        return True
    except Exception:
        logger.warning("登录态可能已过期（未检测到主时间线）")
        return False


def save_cookies(context: BrowserContext, cookies_path: str):
    """保存当前上下文的 cookies"""
    os.makedirs(os.path.dirname(cookies_path), exist_ok=True)
    context.storage_state(path=cookies_path)
    os.chmod(cookies_path, 0o600)
    logger.info(f"Cookies 已保存到 {cookies_path}")


def handle_expired_login(cookies_path: str):
    """Cookie 过期处理：发送通知，提示用户运行 login.py"""
    msg = "X 登录态已过期，请运行 python scripts/login.py 重新登录"
    logger.error(msg)
    send_macos_notification("X 动态抓取", msg)
    raise RuntimeError(msg)
