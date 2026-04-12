#!/usr/bin/env python3
"""
独立登录脚本：以有头模式启动浏览器，用户手动登录 X，然后保存 cookies。
使用方法：python scripts/login.py
"""
import os
import sys

# 确保能导入项目模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright


def main():
    cookies_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data",
        "cookies.json",
    )
    os.makedirs(os.path.dirname(cookies_path), exist_ok=True)

    print("=" * 50)
    print("X (Twitter) 登录工具")
    print("=" * 50)
    print()
    print("即将打开浏览器，请在浏览器中手动登录你的 X 账号。")
    print("登录成功后，回到终端按 Enter 保存 cookies。")
    print()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()
        page.goto("https://x.com/login", wait_until="domcontentloaded")

        input("\n✅ 登录完成后，按 Enter 保存 cookies...")

        # 保存
        context.storage_state(path=cookies_path)
        os.chmod(cookies_path, 0o600)
        print(f"\n🎉 Cookies 已保存到: {cookies_path}")

        browser.close()


if __name__ == "__main__":
    main()
