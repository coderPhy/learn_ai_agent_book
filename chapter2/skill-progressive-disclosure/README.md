# 最小三层 Skill 实验

这个小实验用会议速记整理演示 Skill 的渐进式披露。Skill 元数据、核心说明、参考文档和脚本均使用中文。想先看核心内容，可以直接打开 [`SKILL.md`](skills/meeting-brief/SKILL.md)。

## 三层分别是什么

1. **元数据**：程序启动时只扫描 `SKILL.md` 顶部的 `name` 和 `description`，将它们放进系统提示。
2. **核心流程**：模型调用 `read_skill` 后才读到 `SKILL.md` 正文。
3. **细则与脚本**：模型按核心流程调用 `read_skill_file`，读取 `references/format.md` 和 `scripts/check_brief.py`，再调用 `run_skill_script` 检查草稿格式。

实现只有一个 Skill、两个读取工具和一个脚本执行工具。脚本只检查纪要是否包含四个必需标题，不改写内容。

## 运行

在本目录执行：

```bash
cp env.example .env
# 编辑 .env，填入 OPENAI_API_KEY。兼容接口可设置 OPENAI_BASE_URL。
python -m pip install -r requirements.txt
python demo.py
```

也可替换默认任务：

```bash
python demo.py --task "把这段速记整理成纪要：周一确定试点范围，陈负责周三前发名单。"
```

模型通过 `OPENAI_MODEL` 配置，默认值为 `gpt-4o-mini`。`MAX_ROUNDS` 控制最多的模型调用轮数。

## 运行记录

每次运行会在 `runs/<时间戳>/` 新建文件：

- `model_calls.jsonl`：每轮的请求消息与工具定义、模型响应、工具调用、结束原因和用量。发生 API 错误时也会写下该轮请求和错误。
- `messages.jsonl`：按追加顺序记录系统/用户消息、模型消息和工具返回。
- `answer.md`：最后的回答。

记录含完整提示词和模型输出，因此运行文件留在本地且由 `.gitignore` 忽略。检查调用顺序时，可在 `model_calls.jsonl` 里依次找 `read_skill`、`read_skill_file` 和 `run_skill_script`。

## 无需 API 的检查

```bash
python -m unittest discover -s tests -v
```
