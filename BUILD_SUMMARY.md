# 构建总结

## 目标

把现有 `/Users/shuini/.codex/skills/story-to-script` 文档型 skill 包装成一个独立的 Python + LangGraph 可恢复 Agent 项目，同时不改写原 skill 的核心规则。

## 已实现

- 新建独立项目：`/Users/shuini/Documents/Codex/story-to-script-agent`
- 使用 LangGraph `StateGraph` 实现完整流程：
  `load_story -> type_detector -> quality_gate -> confirm -> analysis -> outline -> trial -> script -> doctor -> final -> outputs`
- 使用 SQLite checkpoint：
  `outputs/checkpoints.sqlite`
- 使用 LangGraph `interrupt()` 实现人工确认点：
  - 类型检测后
  - 分支分析后
  - 分集大纲后
  - 试写后
  - Script Doctor 后
- 通过 `skill_loader.py` 读取并复用原 skill：
  - `SKILL.md`
  - `workflow.md`
  - `agents/*.md`
  - `assets/*.md`
- 所有阶段产物落盘到：
  `outputs/{故事名}/`
- 质量门统一结构化输出：

```json
{
  "status": "PASS|FAIL|NEEDS_USER",
  "stage": "...",
  "issues": [],
  "return_to": null,
  "summary": "..."
}
```

## CLI

```bash
python -m story_to_script_agent.cli start --story examples/sample_story.md --title "示例故事"
python -m story_to_script_agent.cli resume --thread-id "示例故事" --approve
python -m story_to_script_agent.cli status --thread-id "示例故事"
```

## 验证结果

已在无 `OPENAI_API_KEY` 的本地占位模式下验证：

- `python -m compileall -q src`
- `python -m pip install -e .`
- `start` 能读取 `examples/sample_story.md`
- `start` 能暂停在第一个确认点
- 第一个确认点前已生成：
  - `outputs/示例故事/type_detection.md`
  - `outputs/示例故事/state.json`
  - `outputs/示例故事/quality_reports/type.json`
- 多次 `resume --approve` 能跨进程恢复并跑完整流程
- 最终 `status` 为 `complete`

## 当前限制

- 无 `OPENAI_API_KEY` 时使用本地占位生成器，只验证工程流程，不代表真实改编质量。
- FAIL 回流路由已实现，但实际返工质量依赖模型输出可靠的 `return_to`。
- 第一版没有 UI、后台队列或外部数据库服务。
- `outputs/` 下的运行产物和 SQLite checkpoint 默认不纳入 git。

## 主要文件

- `src/story_to_script_agent/graph.py`：LangGraph 拓扑、checkpoint、interrupt
- `src/story_to_script_agent/state.py`：状态结构
- `src/story_to_script_agent/skill_loader.py`：原 skill 文档加载
- `src/story_to_script_agent/llm.py`：OpenAI 调用和本地占位生成器
- `src/story_to_script_agent/io_utils.py`：输出目录、artifact、state snapshot
- `src/story_to_script_agent/cli.py`：start/resume/status CLI
- `src/story_to_script_agent/nodes/`：各阶段节点
