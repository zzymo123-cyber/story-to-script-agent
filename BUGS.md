# story-to-script-agent 待修复 Bug 清单

本文件供新 Qoder 会话读取，继承当前工作上下文。

## 项目位置

- 项目根目录：`D:\story-to-script-agent`
- venv：`D:\story-to-script-agent\.venv`
- 故事输入文件：`D:\story-to-script-agent\outputs\story_input.md`（已写入完整故事）
- Skill root：`C:\Users\boomer\.qoder\skills\story-to-script`

## 环境变量

```
AI_STUDIO_TOKEN=05387d1ed221af9323482b7cbe6994dd
STORY_AGENT_MODEL=claude-sonnet-4-6
STORY_AGENT_SKILL_ROOT=C:\Users\boomer\.qoder\skills\story-to-script
```

## 已修复的 Bug

### Bug 1: `return_to` 路由名不匹配
- 文件：`src/story_to_script_agent/nodes/quality_gate.py`
- 问题：LLM 返回 `return_to: "type-detector"` 或 `"agents/type_detector.md"`，但图节点名是 `type_detector`
- 修复：新增 `_normalize_return_to()` 函数，去路径/后缀/转下划线/验证合法节点名

### Bug 2: `max_tokens=4096` 导致分析产物截断
- 文件：`src/story_to_script_agent/llm.py`
- 问题：4096 tokens 不够生成完整的悬疑分析表格，导致输出截断 → 质量门 FAIL → 无限循环
- 修复：`max_tokens` 从 4096 改为 16384

## 待修复的 Bug（按优先级）

### P1: 质量门 JSON 解析频繁失败
- 文件：`src/story_to_script_agent/nodes/quality_gate.py` 的 `parse_gate_result()`
- 问题：LLM 返回的 JSON 被 markdown 代码围栏包裹（` ```json ... ``` `），或含格式错误（未转义引号、截断），导致 `json.loads` 失败，触发 NEEDS_USER
- 修法：
  1. 提取 JSON 前先 strip 代码围栏
  2. 加截断 JSON 修复逻辑（补全缺失的 `]}` ）
- 验证：跑完整流程，确认各阶段质量门不再因 JSON 解析失败而返回 NEEDS_USER

### P2: 质量门 FAIL 无限循环无退出机制
- 文件：`src/story_to_script_agent/state.py` + `src/story_to_script_agent/nodes/quality_gate.py` 的 `route_gate()`
- 问题：FAIL 时路由回上游节点重做，无重试上限，可能无限循环
- 修法：
  1. state 中加 `retry_counts: dict[str, int]` 字段
  2. `route_gate()` 中检查重试次数，超 3 次强制转 NEEDS_USER
- 验证：故意触发质量门 FAIL，确认 3 次后不再循环

### P3: Windows GBK 编码崩溃
- 文件：`src/story_to_script_agent/cli.py` 第 79 行
- 问题：`print(json.dumps(..., ensure_ascii=False))` 在 Windows GBK 终端下遇 emoji/特殊 Unicode 崩溃
- 修法：在 `main()` 入口加 `sys.stdout.reconfigure(encoding='utf-8')`，或改用 `ensure_ascii=True`
- 验证：运行 `story-to-script-agent status --thread-id 测试01` 不崩溃

## 运行命令

```powershell
# 激活 venv
D:\story-to-script-agent\.venv\Scripts\activate

# 设置环境变量
$env:AI_STUDIO_TOKEN = "05387d1ed221af9323482b7cbe6994dd"
$env:STORY_AGENT_MODEL = "claude-sonnet-4-6"
$env:STORY_AGENT_SKILL_ROOT = "C:\Users\boomer\.qoder\skills\story-to-script"

# 清理旧数据
Remove-Item -Recurse -Force "D:\story-to-script-agent\outputs\测试01" -ErrorAction SilentlyContinue
Remove-Item -Force "D:\story-to-script-agent\checkpoints.db" -ErrorAction SilentlyContinue
Remove-Item -Force "D:\story-to-script-agent\outputs\checkpoints.sqlite" -ErrorAction SilentlyContinue

# 启动
story-to-script-agent start --story "D:\story-to-script-agent\outputs\story_input.md" --title "测试01"

# 每阶段确认
story-to-script-agent resume --thread-id "测试01" --approve

# 查看状态
story-to-script-agent status --thread-id "测试01"
```

注意：PowerShell 通过 `-ExecutionPolicy Bypass -File` 运行脚本文件来设置环境变量（直接在命令行设 `$env:` 会因编码问题失效）。
