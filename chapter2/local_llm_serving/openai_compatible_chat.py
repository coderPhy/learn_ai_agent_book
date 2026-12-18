"""用 OpenAI SDK 的 Chat Completions 兼容接口执行一个本地工具。"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from openai import OpenAI


MODEL = "qwen3:0.6b"
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",  # 本地 Ollama 不校验这个值，SDK 参数要求提供
)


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
    {"role": "user", "content": "现在上海几点？请使用工具查询。"}
]

# 第一次请求：模型根据工具定义决定是否调用工具。
response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    tools=tools,
    tool_choice="auto",
    temperature=0,
)

print(json.dumps(json.loads(response.json()), indent=2, ensure_ascii=False))

assistant_message = response.choices[0].message

if not assistant_message.tool_calls:
    print("模型回复：", assistant_message.content or "")
else:
    # 把 assistant 的工具调用请求保留在对话历史中。
    messages.append(assistant_message.model_dump(exclude_none=True))

    # Harness 执行工具，并用 tool_call_id 关联回执与调用。
    for tool_call in assistant_message.tool_calls:
        arguments = json.loads(tool_call.function.arguments)
        if tool_call.function.name == "get_current_time":
            result = get_current_time(**arguments)
        else:
            result = f"未知工具：{tool_call.function.name}"

        print(f"工具执行结果：{result}")
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            }
        )

    # 第二次请求：模型读取工具结果并生成最终答复。
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0,
    )
    print("模型回复：", response.choices[0].message.content or "")
