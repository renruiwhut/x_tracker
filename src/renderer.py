import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List

from src.models import Tweet, UserSummary

logger = logging.getLogger(__name__)

# 北京时间
CST = timezone(timedelta(hours=8))


def render_markdown(summaries: List[UserSummary], output_dir: str) -> str:
    """将用户摘要渲染为 Markdown 文件，返回文件路径"""
    now_cst = datetime.now(CST)
    date_str = now_cst.strftime("%Y-%m-%d")
    filename = f"{date_str}.md"
    filepath = os.path.join(output_dir, filename)
    os.makedirs(output_dir, exist_ok=True)

    total_tweets = sum(len(s.tweets) for s in summaries)
    users_with_tweets = sum(1 for s in summaries if s.tweets)

    lines = []
    lines.append(f"# X 动态摘要 - {date_str}")
    lines.append("")
    lines.append(f"> 生成时间：{now_cst.strftime('%Y-%m-%d %H:%M:%S')} (CST)")

    cutoff_cst = now_cst - timedelta(hours=24)
    lines.append(
        f"> 抓取范围：{cutoff_cst.strftime('%Y-%m-%d %H:%M')} ~ {now_cst.strftime('%Y-%m-%d %H:%M')}"
    )
    lines.append(f"> 共抓取 {len(summaries)} 位用户，{total_tweets} 条推文")
    lines.append("")

    if total_tweets == 0:
        lines.append("*最近 24 小时内没有新动态。*")
    else:
        for summary in summaries:
            if not summary.tweets:
                continue

            lines.append("---")
            lines.append("")
            lines.append(
                f"## @{summary.username} ({summary.display_name or summary.username})"
            )
            lines.append("")

            for i, tweet in enumerate(summary.tweets, 1):
                tweet_time_cst = tweet.published_at.astimezone(CST)
                time_str = tweet_time_cst.strftime("%Y-%m-%d %H:%M")

                # 推文标题：截取内容前30字
                title = tweet.content[:30].replace("\n", " ")
                if len(tweet.content) > 30:
                    title += "..."
                if tweet.is_retweet:
                    title = f"[转推] {title}"

                lines.append(f"### {i}. {title}")
                lines.append("")

                # 元信息
                meta_parts = [f"发布时间：{time_str} (CST)"]
                metrics = []
                if tweet.likes:
                    metrics.append(f"赞 {_format_number(tweet.likes)}")
                if tweet.retweets:
                    metrics.append(f"转发 {_format_number(tweet.retweets)}")
                if tweet.replies:
                    metrics.append(f"回复 {_format_number(tweet.replies)}")
                if tweet.views:
                    metrics.append(f"浏览 {_format_number(tweet.views)}")

                meta_line = meta_parts[0]
                if metrics:
                    meta_line += " | " + " | ".join(metrics)
                lines.append(f"> {meta_line}")
                lines.append("")

                if tweet.media_type != "none":
                    lines.append(f"📎 包含{'图片' if tweet.media_type == 'image' else '视频'}")
                    lines.append("")

                # 推文内容
                lines.append(tweet.content)
                lines.append("")

                if tweet.url:
                    lines.append(f"[原文链接]({tweet.url})")
                    lines.append("")

    # 无动态的用户列表
    silent_users = [s for s in summaries if not s.tweets]
    if silent_users:
        lines.append("---")
        lines.append("")
        lines.append("## 最近 24h 无动态")
        lines.append("")
        names = ", ".join(f"@{u.username}" for u in silent_users)
        lines.append(names)
        lines.append("")

    content = "\n".join(lines)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    logger.info(f"Markdown 摘要已生成: {filepath}")
    return filepath


def _format_number(n: int) -> str:
    """格式化数字：1234 -> 1.2K"""
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)
