# X 动态自动抓取方案

## 技术选型

| 层面 | 选型 | 理由 |
|------|------|------|
| 浏览器自动化 | Playwright (Python) | 原生支持 Chromium，内置等待机制，stealth 插件降低反爬检测 |
| 反检测 | playwright-stealth | 修改 webdriver 指纹 |
| Markdown 生成 | 纯 Python 字符串模板 | 需求简单无需模板引擎 |
| 定时调度 | macOS launchd（主） / crontab（备） | launchd 支持睡眠后补执行 |
| 配置管理 | YAML (PyYAML) | 可读性好 |

## 架构

```
Config Manager → Auth Manager → Scraper Engine → Parser & Filter → Renderer (Markdown)
                                       ↕
                                 Logger / Retry
```

## 模块划分

| 模块 | 文件 | 职责 |
|------|------|------|
| Config | `config/settings.yaml` + `src/config.py` | 配置加载 |
| Auth | `src/auth.py` | Cookie 管理、登录态检测 |
| Scraper | `src/scraper.py` | 页面导航、滚动、抓取 |
| Selectors | `src/selectors.py` | CSS 选择器集中定义 |
| Parser | `src/parser.py` | DOM 解析 + 24h 过滤 |
| Renderer | `src/renderer.py` | Markdown 生成 |
| Retry | `src/retry.py` | 重试/退避装饰器 |
| Models | `src/models.py` | 数据类 Tweet, UserSummary |
| Entry | `main.py` | 编排入口 |

## 数据流

1. 读取配置
2. 启动 Playwright，加载 cookies 恢复登录态
3. 访问用户 following 页面，提取关注列表
4. 逐个访问关注用户主页，滚动加载推文
5. 解析 DOM 提取推文数据，过滤最近 24h
6. 渲染 Markdown，写入 `output/YYYY-MM-DD.md`

## 关键选择器

```python
TWEET_ARTICLE = 'article[data-testid="tweet"]'
TWEET_TEXT = '[data-testid="tweetText"]'
TWEET_TIME = 'time'
USER_CELL = '[data-testid="UserCell"]'
```

## 反爬策略

- playwright-stealth 注入反检测
- 操作间随机延迟 2-5s
- 单次 ≤50 用户，超出分批
- Cookie 持久化，过期时 headed 模式重新登录

## 定时任务

macOS launchd plist: `~/Library/LaunchAgents/com.renrui.x-digest.plist`
- Hour=10, Minute=0 (北京时间)
- 支持睡眠后补执行

## 目录结构

```
harness_engineering/
├── main.py
├── requirements.txt
├── config/settings.yaml
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── auth.py
│   ├── scraper.py
│   ├── selectors.py
│   ├── parser.py
│   ├── renderer.py
│   ├── retry.py
│   └── models.py
├── data/cookies.json (gitignore)
├── output/ (gitignore)
├── logs/ (gitignore)
├── scripts/
│   ├── setup.sh
│   └── login.py
└── .gitignore
```

## 实施步骤

1. 环境搭建 + 登录脚本
2. 核心抓取逻辑 (scraper + parser)
3. Markdown 渲染
4. 编排 + 错误处理
5. 定时任务 + 测试
