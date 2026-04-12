#!/usr/bin/env python3
"""
从 Chrome 用户数据目录导出 x.com 的 cookies 到 Playwright storage state 文件。
只需运行一次（运行时 Chrome 必须关闭），之后 main.py 就能直接用导出的 cookies。

使用方法：python3 scripts/export_chrome_cookies.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright

CHROME_USER_DATA = os.path.expanduser("~/Library/Application Support/Google/Chrome")
COOKIES_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "cookies.json",
)


def main():
    os.makedirs(os.path.dirname(COOKIES_PATH), exist_ok=True)

    print("正在从 Chrome 导出 x.com 登录态...")
    print("（请确保 Chrome 已完全退出）\n")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            CHROME_USER_DATA,
            channel="chrome",
            headless=True,
            viewport={"width": 1280, "height": 900},
        )

        # 访问 x.com 触发 cookie 加载
        page = context.new_page()
        page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3000)

        # 导出 storage state
        context.storage_state(path=COOKIES_PATH)
        os.chmod(COOKIES_PATH, 0o600)
        context.close()

    print(f"导出成功！Cookies 已保存到: {COOKIES_PATH}")
    print("之后运行 main.py 无需退出 Chrome。")


if __name__ == "__main__":
    main()
