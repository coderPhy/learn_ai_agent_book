import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import demo


class SkillDisclosureTests(unittest.TestCase):
    def test_catalog_contains_only_frontmatter_description(self):
        catalog = demo.scan_catalog()
        self.assertEqual(
            catalog["会议纪要"]["description"],
            "将会议速记整理成简洁、忠于原文的纪要，列出结论、决定、行动项和待确认事项。",
        )
        prompt = demo.build_system_prompt(catalog)
        self.assertIn("第一层，仅元数据", prompt)
        self.assertNotIn("## 核心步骤", prompt)

    def test_core_reference_and_script_are_loaded_on_demand(self):
        catalog = demo.scan_catalog()
        core = demo.read_skill(catalog, "会议纪要")
        reference = demo.read_skill_file(
            catalog, "会议纪要", "references/format.md"
        )
        script = demo.read_skill_file(
            catalog, "会议纪要", "scripts/check_brief.py"
        )
        self.assertIn("## 核心步骤", core)
        self.assertIn("## 行动项", reference)
        self.assertIn("def check_brief", script)

    def test_skill_script_runs_and_checks_required_headings(self):
        catalog = demo.scan_catalog()
        valid_text = "\n".join(
            ["## 结论", "已完成", "## 决定", "无", "## 行动项", "无", "## 待确认", "无"]
        )
        valid_result = json.loads(
            demo.run_skill_script(catalog, "会议纪要", "check_brief.py", valid_text)
        )
        self.assertEqual(valid_result["exit_code"], 0)
        self.assertIn('"通过": true', valid_result["stdout"])
        invalid_result = json.loads(
            demo.run_skill_script(catalog, "会议纪要", "check_brief.py", "草稿")
        )
        self.assertEqual(invalid_result["exit_code"], 1)

    def test_reference_path_cannot_escape_skill_directory(self):
        catalog = demo.scan_catalog()
        result = demo.read_skill_file(catalog, "会议纪要", "../../../../README.md")
        self.assertIn("必须位于 Skill 目录内", result)

    def test_each_model_round_and_message_is_written(self):
        class Message:
            def __init__(self, content=None, tool_calls=None):
                self.role = "assistant"
                self.content = content
                self.tool_calls = tool_calls

            def model_dump(self, exclude_none=True):
                result = {"role": self.role}
                if self.content is not None:
                    result["content"] = self.content
                if self.tool_calls is not None:
                    result["tool_calls"] = self.tool_calls
                return result

        def tool_call(call_id, name, arguments):
            return {
                "id": call_id,
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)},
            }

        replies = [
            Message(tool_calls=[tool_call("call-1", "read_skill", {"name": "会议纪要"})]),
            Message(tool_calls=[tool_call("call-2", "read_skill_file", {
                "name": "会议纪要", "path": "references/format.md"
            })]),
            Message(tool_calls=[tool_call("call-3", "run_skill_script", {
                "name": "会议纪要",
                "script": "check_brief.py",
                "text": "## 结论\n已整理。\n## 决定\n无\n## 行动项\n无\n## 待确认\n无",
            })]),
            Message(content="## 结论\n已整理。"),
        ]

        class Completions:
            def create(self, **kwargs):
                message = replies.pop(0)
                return types.SimpleNamespace(
                    choices=[types.SimpleNamespace(message=message, finish_reason="stop")],
                    usage=None,
                )

        fake_client = types.SimpleNamespace(
            chat=types.SimpleNamespace(completions=Completions())
        )
        dotenv_module = types.ModuleType("dotenv")
        dotenv_module.load_dotenv = lambda *_args, **_kwargs: None
        openai_module = types.ModuleType("openai")
        openai_module.OpenAI = lambda **_kwargs: fake_client

        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "run"
            with patch.dict(
                sys.modules,
                {"dotenv": dotenv_module, "openai": openai_module},
            ), patch.dict(
                os.environ,
                {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model", "MAX_ROUNDS": "4"},
                clear=False,
            ):
                os.environ.pop("OPENAI_BASE_URL", None)
                answer = demo.run("请整理", output_dir=output_dir)

            calls = [
                json.loads(line)
                for line in (output_dir / "model_calls.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            messages = [
                json.loads(line)
                for line in (output_dir / "messages.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            self.assertIn("已整理", answer)
            self.assertEqual(len(calls), 4)
            self.assertEqual(len(messages), 9)
            self.assertEqual(calls[1]["request_messages"][-1]["role"], "tool")
            self.assertEqual(
                calls[2]["request_messages"][-1]["content"],
                demo.read_skill_file(
                    demo.scan_catalog(), "会议纪要", "references/format.md"
                ),
            )
            self.assertIn("已整理", (output_dir / "answer.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
