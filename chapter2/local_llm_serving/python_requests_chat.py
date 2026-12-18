"""用 requests 调用 Ollama 原生 API，并手动执行一个工具。"""

from asyncio import ensure_future
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import requests


OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:0.6b"


def get_current_time(timezone: str) -> str:
    """查询 IANA 时区对应的当前时间。"""
    try:
        current_time = datetime.now(ZoneInfo(timezone))
    except Exception as exc:
        return f"无效的时区 {timezone}: {exc}"
    return current_time.isoformat(timespec="seconds")


tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "查询指定 IANA 时区的当前日期和时间",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "IANA 时区，例如 Asia/Shanghai",
                    }
                },
                "required": ["timezone"],
            },
        },
    }
]

messages = [
    {
        "role": "user",
        "content": "现在上海几点？请使用工具查询。",
    }
]

# 第一次请求：模型根据工具定义决定是否调用工具。
response = requests.post(
    OLLAMA_CHAT_URL,
    json={
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "think": False,
        "stream": False,
    },
    timeout=120,
)
response.raise_for_status()
assistant_message = response.json()["message"]
print(json.dumps(response.json(), indent=2, ensure_ascii=False))
messages.append(assistant_message)

tool_calls = assistant_message.get("tool_calls", [])
if not tool_calls:
    print("模型回复：", assistant_message.get("content", ""))
else:
    # Harness 执行模型请求的函数，并把结果作为 tool 消息加入历史。
    for tool_call in tool_calls:
        function = tool_call["function"]
        arguments = function.get("arguments", {})
        if isinstance(arguments, str):
            arguments = json.loads(arguments)

        if function["name"] != "get_current_time":
            result = f"未知工具：{function['name']}"
        else:
            result = get_current_time(**arguments)

        print(f"工具执行结果：{result}")
        messages.append({"role": "tool", "content": result})

    # 第二次请求：模型根据工具结果生成答复。
    response = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": MODEL,
            "messages": messages,
            "tools": tools,
            "think": False,
            "stream": False,
        },
        timeout=120,
    )
    response.raise_for_status()
    final_message = response.json()["message"]
    print("模型回复：", final_message.get("content", ""))
