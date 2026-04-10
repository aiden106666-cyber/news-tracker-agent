from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class AgentMessage:
    """Agent 间传递的标准消息格式"""
    sender: str           # 发送者："collector" / "analyzer" / "reporter"
    content: dict         # 消息内容（每个 Agent 定义自己的 schema）
    timestamp: str = ""   # 时间戳，自动填充
    status: str = "success"   # "success" / "error"
    error_msg: str = ""   # 错误信息

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
