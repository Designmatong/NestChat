"""日志模块 —— 支持文件轮转，避免日志无限膨胀"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_FILE = LOG_DIR / "error.log"

# 确保日志目录存在
os.makedirs(LOG_DIR, exist_ok=True)

_handler = RotatingFileHandler(
    str(LOG_FILE),
    maxBytes=1_048_576,    # 1 MB
    backupCount=3,
    encoding="utf-8",
)
_handler.setLevel(logging.INFO)
_handler.setFormatter(logging.Formatter(
    "[%(asctime)s] %(levelname)s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
))

_logger = logging.getLogger("llm-chat")
_logger.setLevel(logging.DEBUG)
_logger.addHandler(_handler)


def get_logger(name: str = "llm-chat") -> logging.Logger:
    """获取 logger 实例（自动前缀 llm-chat. 确保继承 handler）"""
    if not name.startswith("llm-chat"):
        name = f"llm-chat.{name}"
    return logging.getLogger(name)
