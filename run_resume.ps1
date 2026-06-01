$env:AI_STUDIO_TOKEN = "05387d1ed221af9323482b7cbe6994dd"
$env:STORY_AGENT_MODEL = "claude-sonnet-4-6"
$env:STORY_AGENT_SKILL_ROOT = "C:\Users\boomer\.qoder\skills\story-to-script"
& "D:\story-to-script-agent\.venv\Scripts\activate.ps1"
story-to-script-agent resume --thread-id "测试01" --approve
