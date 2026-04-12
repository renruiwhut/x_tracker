#!/usr/bin/env python3
"""
安装/卸载 macOS launchd 定时任务。
用法：
  python3 scripts/install_schedule.py install   # 安装定时任务（每天10:00执行）
  python3 scripts/install_schedule.py uninstall  # 卸载定时任务
"""
import os
import subprocess
import sys

LABEL = "com.renrui.x-digest"
PLIST_PATH = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PLIST_CONTENT = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>{LABEL}</string>
    <key>ProgramArguments</key>
    <array>
        <string>{sys.executable}</string>
        <string>{PROJECT_DIR}/main.py</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>10</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>{PROJECT_DIR}/logs/launchd_stdout.log</string>
    <key>StandardErrorPath</key>
    <string>{PROJECT_DIR}/logs/launchd_stderr.log</string>
    <key>WorkingDirectory</key>
    <string>{PROJECT_DIR}</string>
</dict>
</plist>
"""


def install():
    # 先卸载已有的
    uninstall(quiet=True)

    os.makedirs(os.path.dirname(PLIST_PATH), exist_ok=True)
    with open(PLIST_PATH, "w") as f:
        f.write(PLIST_CONTENT)

    subprocess.run(["launchctl", "load", PLIST_PATH], check=True)
    print(f"定时任务已安装！每天 10:00 自动执行。")
    print(f"plist 路径: {PLIST_PATH}")
    print(f"手动触发测试: launchctl start {LABEL}")


def uninstall(quiet=False):
    if os.path.exists(PLIST_PATH):
        subprocess.run(
            ["launchctl", "unload", PLIST_PATH],
            capture_output=True,
        )
        os.remove(PLIST_PATH)
        if not quiet:
            print("定时任务已卸载。")
    elif not quiet:
        print("未找到已安装的定时任务。")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("install", "uninstall"):
        print("用法: python3 scripts/install_schedule.py [install|uninstall]")
        sys.exit(1)

    if sys.argv[1] == "install":
        install()
    else:
        uninstall()
