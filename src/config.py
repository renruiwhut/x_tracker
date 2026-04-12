import os
import yaml


def load_config(config_path: str = None) -> dict:
    """加载 YAML 配置文件"""
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config",
            "settings.yaml",
        )

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 设置默认值
    defaults = {
        "cookies_path": "data/cookies.json",
        "output_dir": "output",
        "log_dir": "logs",
        "max_scroll_per_user": 5,
        "scroll_pause_sec": 3.0,
        "delay_between_users": [5, 12],
        "max_following_to_fetch": 50,
        "retry_max_attempts": 3,
        "retry_backoff_base": 5,
        "headless": True,
    }
    for key, default in defaults.items():
        if key not in config or config[key] is None:
            config[key] = default

    return config
