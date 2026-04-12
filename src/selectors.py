"""
X/Twitter CSS 选择器集中管理。
X 频繁更改 DOM，所有选择器集中在此便于维护。
"""

# 推文相关
TWEET_ARTICLE = 'article[data-testid="tweet"]'
TWEET_TEXT = '[data-testid="tweetText"]'
TWEET_TIME = "time[datetime]"
TWEET_USER_NAME = '[data-testid="User-Name"]'

# 互动数据 — 使用 aria-label 作为主选择器，data-testid 作备选
TWEET_LIKE = '[data-testid="like"] span, [data-testid="unlike"] span'
TWEET_RETWEET = '[data-testid="retweet"] span'
TWEET_REPLY = '[data-testid="reply"] span'

# 用户页面
USER_CELL = '[data-testid="UserCell"]'
USER_CELL_LINK = '[data-testid="UserCell"] a[role="link"]'

# 登录态检测
LOGIN_FORM = 'form[action="/i/flow/login"]'
HOME_TIMELINE = '[data-testid="primaryColumn"]'

# 媒体
TWEET_MEDIA_IMAGE = '[data-testid="tweetPhoto"]'
TWEET_MEDIA_VIDEO = '[data-testid="videoPlayer"]'


def validate_selectors(page) -> dict:
    """在页面上检测关键选择器是否仍然有效，返回 {selector_name: bool}"""
    critical = {
        "TWEET_ARTICLE": TWEET_ARTICLE,
        "TWEET_TEXT": TWEET_TEXT,
        "TWEET_TIME": TWEET_TIME,
    }
    results = {}
    for name, sel in critical.items():
        try:
            count = page.locator(sel).count()
            results[name] = count > 0
        except Exception:
            results[name] = False
    return results
