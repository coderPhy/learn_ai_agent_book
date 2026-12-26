#!/usr/bin/env python3
"""检查会议纪要是否包含规定的四个标题。"""

import json
import sys


# 纪要应该依次包含这四个标题。
REQUIRED_HEADINGS = [
    "## 结论",
    "## 决定",
    "## 行动项",
    "## 待确认",
]


def check_brief(text):
    """检查 text 里有没有每一个必需标题。"""

    # 先准备一个空列表，专门收集没找到的标题。
    missing_headings = []

    # 一个一个检查必需标题。
    for heading in REQUIRED_HEADINGS:
        # `in` 用来判断 heading 这段文字是否出现在纪要 text 里。
        if heading not in text:
            missing_headings.append(heading)

    # 没有缺失标题就算通过。否则把缺少的标题一起返回。
    passed = len(missing_headings) == 0
    return {
        "通过": passed,
        "缺失标题": missing_headings,
    }


if __name__ == "__main__":
    # 从标准输入读取要检查的纪要全文。
    # Agent 调用这个脚本时，会把纪要文本送到这里。
    brief_text = sys.stdin.read()

    # 执行检查，并把结果变成 JSON 文字，方便 Agent 读取。
    result = check_brief(brief_text)
    print(json.dumps(result, ensure_ascii=False))

    # 退出码 0 表示通过，1 表示没通过。
    # 命令行和 Agent 都可以用它判断检查结果。
    if result["通过"]:
        sys.exit(0)
    else:
        sys.exit(1)
