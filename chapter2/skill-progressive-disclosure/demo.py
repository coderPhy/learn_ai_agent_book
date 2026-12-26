#!/usr/bin/env python3
"""A tiny OpenAI-compatible demo of three-layer Skill disclosure."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_skill",
            "description": "读取指定 Skill 的核心说明（第二层披露）。",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_skill_file",
            "description": "读取指定 Skill 目录内的参考文件或脚本源码（第三层披露）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "path": {"type": "string"},
                },
                "required": ["name", "path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_skill_script",
            "description": "运行 Skill 的 scripts 目录中的 Python 脚本，并传入待检查的纪要文本。",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "script": {"type": "string"},
                    "text": {"type": "string"},
                },
                "required": ["name", "script", "text"],
                "additionalProperties": False,
            },
        },
    },
]


def parse_frontmatter(text: str) -> dict[str, str]:
    """Parse the two simple scalar fields used by this demo's Skill files."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end < 0:
        return {}
    metadata: dict[str, str] = {}
    for line in text[4:end].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip()] = value.strip().strip("\"'")
    return metadata


def scan_catalog(skills_dir: Path = SKILLS_DIR) -> dict[str, dict[str, Any]]:
    """Read only each Skill's frontmatter, keeping its body out of the prompt."""
    catalog: dict[str, dict[str, Any]] = {}
    for skill_path in sorted(skills_dir.glob("*/SKILL.md")):
        metadata = parse_frontmatter(skill_path.read_text(encoding="utf-8"))
        name = metadata.get("name", skill_path.parent.name)
        catalog[name] = {
            "description": metadata.get("description", ""),
            "directory": skill_path.parent,
        }
    return catalog


def build_system_prompt(catalog: dict[str, dict[str, Any]]) -> str:
    entries = "\n".join(
        f"- {name}: {info['description']}" for name, info in catalog.items()
    )
    return (
        "你是一个可以使用 Skill 的助手。启动时只能看到以下名称和描述组成的薄目录。"
        "任务匹配时，先调用 read_skill 读取核心说明，再按说明调用 read_skill_file "
        "读取所需参考文件或脚本。需要时调用 run_skill_script 执行脚本。"
        "不要猜测尚未披露的 Skill 细节。\n\n"
        f"可用 Skill（第一层，仅元数据）：\n{entries}"
    )


def read_skill(catalog: dict[str, dict[str, Any]], name: str) -> str:
    info = catalog.get(name)
    if not info:
        return f"[错误] 未找到 Skill：{name}"
    return (info["directory"] / "SKILL.md").read_text(encoding="utf-8")


def read_skill_file(
    catalog: dict[str, dict[str, Any]], name: str, relative_path: str
) -> str:
    info = catalog.get(name)
    if not info:
        return f"[错误] 未找到 Skill：{name}"
    directory = info["directory"].resolve()
    target = (directory / relative_path).resolve()
    if not target.is_relative_to(directory):
        return "[错误] 文件路径必须位于 Skill 目录内。"
    if not target.is_file():
        return f"[错误] 找不到文件：{relative_path}"
    return target.read_text(encoding="utf-8")


def run_skill_script(
    catalog: dict[str, dict[str, Any]], name: str, script_name: str, text: str
) -> str:
    """只运行指定 Skill 的 scripts 目录下的 Python 脚本。"""
    info = catalog.get(name)
    if not info:
        return f"[错误] 未找到 Skill：{name}"
    scripts_dir = (info["directory"] / "scripts").resolve()
    script_path = (scripts_dir / script_name).resolve()
    if not script_path.is_relative_to(scripts_dir) or script_path.suffix != ".py":
        return "[错误] 只能运行 Skill scripts 目录中的 Python 脚本。"
    if not script_path.is_file():
        return f"[错误] 找不到脚本：{script_name}"
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            input=text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return "[错误] Skill 脚本运行超过 10 秒，已停止。"
    return json.dumps(
        {"exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr},
        ensure_ascii=False,
    )


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, default=str) + "\n")
        stream.flush()


def model_message_dict(message: Any) -> dict[str, Any]:
    if hasattr(message, "model_dump"):
        return message.model_dump(exclude_none=True)
    return {
        "role": "assistant",
        "content": getattr(message, "content", None),
        "tool_calls": getattr(message, "tool_calls", None),
    }


def dispatch_tool(
    catalog: dict[str, dict[str, Any]], name: str, arguments: dict[str, Any]
) -> str:
    if name == "read_skill":
        return read_skill(catalog, str(arguments.get("name", "")))
    if name == "read_skill_file":
        return read_skill_file(
            catalog,
            str(arguments.get("name", "")),
            str(arguments.get("path", "")),
        )
    if name == "run_skill_script":
        return run_skill_script(
            catalog,
            str(arguments.get("name", "")),
            str(arguments.get("script", "")),
            str(arguments.get("text", "")),
        )
    return f"[错误] 未知工具：{name}"


def run(task: str, output_dir: Path | None = None) -> str:
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("请先复制 env.example 为 .env 并填写 OPENAI_API_KEY。")

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    max_rounds = int(os.getenv("MAX_ROUNDS", "6"))
    if max_rounds < 1:
        raise SystemExit("MAX_ROUNDS 必须大于或等于 1。")
    client_options: dict[str, str] = {"api_key": api_key}
    if os.getenv("OPENAI_BASE_URL"):
        client_options["base_url"] = os.environ["OPENAI_BASE_URL"]
    client = OpenAI(**client_options)

    catalog = scan_catalog()
    if not catalog:
        raise SystemExit(f"在 {SKILLS_DIR} 下没有找到 Skill。")

    if output_dir is None:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        output_dir = ROOT / "runs" / run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    calls_path = output_dir / "model_calls.jsonl"
    messages_path = output_dir / "messages.jsonl"

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": build_system_prompt(catalog)},
        {"role": "user", "content": task},
    ]
    for message in messages:
        append_jsonl(messages_path, {"round": 0, "message": message})

    for round_number in range(1, max_rounds + 1):
        call_record: dict[str, Any] = {
            "round": round_number,
            "started_at": datetime.now().astimezone().isoformat(),
            "model": model,
            "request_messages": messages,
            "request_tools": TOOLS,
            "tool_choice": "auto",
        }
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )
        except Exception as error:
            call_record["status"] = "error"
            call_record["error"] = f"{type(error).__name__}: {error}"
            append_jsonl(calls_path, call_record)
            raise

        choice = response.choices[0]
        assistant_message = model_message_dict(choice.message)
        call_record.update(
            {
                "status": "ok",
                "response_id": getattr(response, "id", None),
                "response_model": getattr(response, "model", None),
                "response_message": assistant_message,
                "finish_reason": choice.finish_reason,
                "usage": response.usage.model_dump(exclude_none=True)
                if response.usage
                else None,
            }
        )
        append_jsonl(calls_path, call_record)
        messages.append(assistant_message)
        append_jsonl(
            messages_path,
            {"round": round_number, "message": assistant_message},
        )

        tool_calls = assistant_message.get("tool_calls") or []
        if not tool_calls:
            answer = assistant_message.get("content") or ""
            (output_dir / "answer.md").write_text(answer + "\n", encoding="utf-8")
            print(f"运行记录：{output_dir}")
            return answer

        for tool_call in tool_calls:
            function = tool_call["function"]
            try:
                arguments = json.loads(function.get("arguments") or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError("工具参数必须是 JSON 对象")
                result = dispatch_tool(catalog, function["name"], arguments)
            except (json.JSONDecodeError, ValueError) as error:
                result = f"[错误] 工具参数无效：{error}"
            tool_message = {
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": result,
            }
            messages.append(tool_message)
            append_jsonl(
                messages_path,
                {"round": round_number, "message": tool_message},
            )

    raise SystemExit(f"已达到 MAX_ROUNDS={max_rounds}，请查看运行记录：{output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--task",
        default=(
            "请按照会议纪要 Skill 整理下面的速记。只写明确的信息，"
            "负责人或日期缺失时标为未提供。\n"
            "速记：周二讨论了移动端改版。决定先上线搜索框优化。林负责周五前"
            "提交交互稿。性能问题下次会议继续确认。"
        ),
    )
    args = parser.parse_args()
    print(run(args.task))


if __name__ == "__main__":
    main()
