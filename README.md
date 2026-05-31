# Story to Script Agent

基于 LangGraph 的可恢复故事转短剧 Agent。它不修改原 `story-to-script` skill，而是从 `/Users/shuini/.codex/skills/story-to-script` 读取 `SKILL.md`、`workflow.md`、`agents/*.md`、`assets/*.md` 作为提示词和规则来源。

## 安装

```bash
cd /Users/shuini/Documents/Codex/story-to-script-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

## 环境变量

```bash
export OPENAI_API_KEY="..."
export STORY_AGENT_MODEL="gpt-4.1-mini"
```

`OPENAI_API_KEY` 为空时，CLI 会使用本地占位生成器，方便验证 LangGraph 流程、checkpoint、interrupt 和文件落盘。真实改编质量需要配置 API key。

可选：

```bash
export STORY_AGENT_SKILL_ROOT="/Users/shuini/.codex/skills/story-to-script"
export STORY_AGENT_OUTPUT_ROOT="/Users/shuini/Documents/Codex/story-to-script-agent/outputs"
export STORY_AGENT_CHECKPOINT_DB="/Users/shuini/Documents/Codex/story-to-script-agent/outputs/checkpoints.sqlite"
```

## 运行

启动新任务，默认 `thread-id` 使用标题：

```bash
python -m story_to_script_agent.cli start --story examples/sample_story.md --title "示例故事"
```

第一次运行会至少执行到类型确认点，并生成：

```text
outputs/示例故事/
├── state.json
├── type_detection.md
└── quality_reports/
    └── type.json
```

恢复并批准当前确认点：

```bash
python -m story_to_script_agent.cli resume --thread-id "示例故事" --approve
```

拒绝当前确认点：

```bash
python -m story_to_script_agent.cli resume --thread-id "示例故事" --reject --notes "类型判断需要改"
```

查看 checkpoint 状态：

```bash
python -m story_to_script_agent.cli status --thread-id "示例故事"
```

## 流程

LangGraph 拓扑：

```text
START
→ load_story
→ type_detector
→ type_quality_gate
→ confirm_type
→ branch_analysis
→ analysis_quality_gate
→ confirm_analysis
→ outline_writer
→ outline_quality_gate
→ confirm_outline
→ trial_script_writer
→ trial_quality_gate
→ confirm_trial
→ batch_script_writer
→ script_doctor
→ doctor_quality_gate
→ confirm_doctor
→ final_quality_gate
→ write_outputs
→ END
```

质量门统一输出结构化 JSON：

```json
{
  "status": "PASS",
  "stage": "type",
  "issues": [],
  "return_to": null,
  "summary": "..."
}
```

## 当前限制

- 第一版是最小可行框架，没有 UI、后台队列或数据库服务。
- 无 API key 时产物是占位内容，只用于验证工程流程。
- FAIL 回流已经有图路由，但重做效果依赖模型按质量门输出可靠的 `return_to`。
