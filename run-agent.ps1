# run-agent.ps1
# 在新 PowerShell 窗口中运行 story-to-script-agent 完整流程
# 用法：右键 -> 用 PowerShell 运行，或在终端执行 .\run-agent.ps1

$ErrorActionPreference = "Stop"

# ── 环境变量 ──────────────────────────────────────────────
$env:AI_STUDIO_TOKEN       = "05387d1ed221af9323482b7cbe6994dd"
$env:STORY_AGENT_MODEL     = "claude-sonnet-4-6"
$env:STORY_AGENT_SKILL_ROOT = "C:\Users\boomer\.qoder\skills\story-to-script"

# ── 路径 ──────────────────────────────────────────────────
$VENV    = "D:\story-to-script-agent\.venv\Scripts\Activate.ps1"
$STORY   = "D:\story-to-script-agent\outputs\story_input.md"
$TITLE   = "测试01"

# ── 激活 venv ─────────────────────────────────────────────
& $VENV

# ── 清理旧数据 ────────────────────────────────────────────
Write-Host ">>> 清理旧数据..." -ForegroundColor Cyan
Remove-Item -Recurse -Force "D:\story-to-script-agent\outputs\$TITLE" -ErrorAction SilentlyContinue
Remove-Item -Force "D:\story-to-script-agent\outputs\checkpoints.sqlite" -ErrorAction SilentlyContinue

# ── 启动 ──────────────────────────────────────────────────
Write-Host ">>> 启动 story-to-script-agent..." -ForegroundColor Cyan
story-to-script-agent start --story $STORY --title $TITLE

# ── 逐阶段 approve 循环 ───────────────────────────────────
Write-Host ""
Write-Host ">>> 流程已暂停，等待你确认。" -ForegroundColor Yellow

while ($true) {
    Write-Host ""
    $choice = Read-Host "操作 [a=approve / r=reject / s=status / q=quit]"

    switch ($choice.Trim().ToLower()) {
        "a" {
            Write-Host ">>> Resume (approve)..." -ForegroundColor Green
            story-to-script-agent resume --thread-id $TITLE --approve
        }
        "r" {
            Write-Host ">>> Resume (reject)..." -ForegroundColor Red
            story-to-script-agent resume --thread-id $TITLE --reject
        }
        "s" {
            Write-Host ">>> 查看状态..." -ForegroundColor Cyan
            story-to-script-agent status --thread-id $TITLE
        }
        "q" {
            Write-Host ">>> 退出。" -ForegroundColor Gray
            break
        }
        default {
            Write-Host "未知操作，请输入 a / r / s / q" -ForegroundColor Yellow
        }
    }

    # 检测是否已完成
    $statusJson = story-to-script-agent status --thread-id $TITLE 2>$null | ConvertFrom-Json -ErrorAction SilentlyContinue
    if ($statusJson -and $statusJson.status -eq "complete") {
        Write-Host ""
        Write-Host ">>> 全流程完成！输出目录：$($statusJson.output_dir)" -ForegroundColor Green
        break
    }
    if ($statusJson -and $statusJson.status -eq "failed") {
        Write-Host ""
        Write-Host ">>> 流程失败：$($statusJson.failure_reason)" -ForegroundColor Red
        break
    }
}

Write-Host ""
Write-Host "按任意键退出..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
