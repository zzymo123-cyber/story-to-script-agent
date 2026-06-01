from __future__ import annotations

import os
import re
from dataclasses import dataclass


SUSPENSE_KEYWORDS = ("案", "尸", "凶", "谜", "真相", "失踪", "犯罪", "线索", "谋杀")


@dataclass
class LLMClient:
    model: str

    def generate(self, stage: str, system_prompt: str, user_prompt: str) -> str:
        api_key = os.getenv("AI_STUDIO_TOKEN")
        if not api_key:
            return self._offline_generate(stage, user_prompt)

        import anthropic

        client = anthropic.Anthropic(
            api_key=api_key,
            base_url="https://idealab.alibaba-inc.com/api/anthropic",
        )
        response = client.messages.create(
            model=self.model,
            max_tokens=16384,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text

    def _offline_generate(self, stage: str, user_prompt: str) -> str:
        source_text = self._extract_source_text(user_prompt)
        genre = "悬疑" if any(k in source_text for k in SUSPENSE_KEYWORDS) else "世情"
        if stage == "type_detector":
            subtype = "犯罪惊悚" if genre == "悬疑" else "都市情感"
            return "\n".join(
                [
                    f"主类型：{genre}（置信度 70%）",
                    f"子类型：{subtype}",
                    "副类型：无",
                    "导语区域：无",
                    "输入完整度：短输入",
                    "判断依据：",
                    "- 本地占位生成器根据故事关键词给出初判。",
                    "- 真实改编请配置 OPENAI_API_KEY 后重新运行或从该阶段恢复。",
                    "处理建议：继续但标注风险",
                ]
            )
        if stage.endswith("_quality_gate"):
            gate_name = stage.removesuffix("_quality_gate")
            return (
                "{\n"
                '  "status": "PASS",\n'
                f'  "stage": "{gate_name}",\n'
                '  "issues": [],\n'
                '  "return_to": null,\n'
                '  "summary": "本地占位质量门通过，仅验证流程。"\n'
                "}"
            )
        if stage == "branch_analysis":
            return "\n".join(
                [
                    "# 分支分析",
                    "",
                    "## 原文事件清单",
                    "- 主角遭遇关系或真相压力。",
                    "- 主角收集关键信息。",
                    "- 主角在公开场合完成反击或揭示。",
                    "",
                    "## 信息差/线索保护",
                    "| 信息 | 观众何时知道 | 角色何时知道 | 保护要求 |",
                    "|---|---|---|---|",
                    "| 核心证据 | 中段逐步确认 | 反击前确认 | 不提前完整解释 |",
                ]
            )
        if stage == "outline_writer":
            return "\n".join(
                [
                    "# 分集大纲",
                    "",
                    "第1集",
                    "戏剧任务：建立主角压力和核心冲突。",
                    "本集阻力：亲密关系和工作关系双重施压。",
                    "本集误判/错位：施压者以为主角会继续忍耐。",
                    "本集只确认的信息：主角发现第一层问题。",
                    "本集必须隐藏的信息：完整证据链。",
                    "本集情绪或悬念推进方式：从受压到开始怀疑。",
                    "梗概：主角被迫面对不公平要求。",
                    "前15秒钩子：登记或会议现场爆出关键冲突。",
                    "核心事件：冲突出现 -> 主角受压 -> 主角发现异常。",
                    "结尾钩子：主角看到一条被隐藏的信息。",
                    "爽点/反转/情绪峰值：主角开始主动收集证据。",
                    "信息差/线索保护：证据只展示局部。",
                    "预估时长：约2分30秒",
                ]
            )
        if stage == "trial_script_writer":
            return "\n".join(
                [
                    "# 第1集试写",
                    "",
                    "## 场景一：内 · 登记大厅 · 日",
                    "",
                    "△ 林秋攥着证件袋，排队屏幕跳到她的号码。",
                    "【屏幕文字】林秋 · 设计师",
                    "**周铭**：今天先把证领了，钱的事回家再说。",
                    "**林秋**：那是我的存款。",
                    "△ 周铭避开她的目光，手机屏幕亮起，备注是“姐姐”。",
                ]
            )
        if stage == "batch_script_writer":
            return "\n".join(
                [
                    "# 第1集",
                    "",
                    "事件链验证：发现转账 -> 追问失败 -> 发现项目异常。",
                    "",
                    "## 场景一：内 · 登记大厅 · 日",
                    "△ 林秋站在窗口前，没有递出证件。",
                    "【屏幕文字】林秋 · 设计师",
                    "**林秋**：先把钱说清楚。",
                ]
            )
        if stage == "script_doctor":
            return "\n".join(
                [
                    "# Script Doctor 审稿",
                    "",
                    "## 总体判断",
                    "结论：通过",
                    "主要问题：本地占位稿仅用于流程验证，真实审稿需配置模型。",
                    "",
                    "## 重写优先级",
                    "| 优先级 | 集数 | 必改原因 | 重写目标 |",
                    "|---|---|---|---|",
                    "| 无 | 无 | 无 | 无 |",
                ]
            )
        return f"# {stage}\n\n本地占位生成内容。"

    def _extract_source_text(self, user_prompt: str) -> str:
        match = re.search(r"原文：\s*(.*)", user_prompt, flags=re.S)
        if match:
            return match.group(1)
        return user_prompt
