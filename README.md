# AI Code Review & Refactor Agent

一个可以直接运行的 AI 代码审查与重构 Agent。它会读取目标仓库的 `git diff`，调用 OpenAI Responses API 生成代码审查报告；也可以让模型输出统一 diff 补丁，并在本地验证后应用。

## 功能

- 自动读取 staged / unstaged / base 分支 diff
- 输出包含严重级别、文件行号、风险原因、修复建议的 Review 报告
- 可选生成重构补丁
- 应用补丁前会先执行 `git apply --check`
- 支持控制模型、推理强度、输出长度和上下文大小
- 默认使用 `gpt-5.5`，适合复杂代码审查；可通过环境变量切换到更便宜的模型

## 快速开始

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
$env:OPENAI_API_KEY="你的 API Key"
```

审查当前仓库未提交的改动：

```powershell
ai-code-agent review --repo .
```

审查 staged 改动：

```powershell
ai-code-agent review --repo . --staged --output review.md
```

审查相对 `main` 的分支改动：

```powershell
ai-code-agent review --repo C:\path\to\repo --base main --output review.md
```

生成重构补丁但不应用：

```powershell
ai-code-agent refactor --repo . --output refactor.patch
```

生成并应用重构补丁：

```powershell
ai-code-agent refactor --repo . --apply
```

## 环境变量

```powershell
$env:OPENAI_API_KEY="sk-..."
$env:OPENAI_MODEL="gpt-5.5"
$env:OPENAI_BASE_URL="https://api.openai.com/v1"
```

## 适合提交表单的项目描述

我构建了一个面向研发团队的 AI 代码审查与重构 Agent，解决人工 Review 容易遗漏安全隐患、性能问题、测试缺口和规范问题的痛点。Agent 会自动读取 git diff，理解改动上下文，定位高风险代码，并生成带文件行号、严重级别、修复建议和测试建议的 Markdown 报告；对于低风险重复问题，还可以生成统一 diff 补丁，并在本地通过 `git apply --check` 验证后应用。核心逻辑包括 diff 提取、变更文件上下文压缩、结构化审查提示词、补丁生成与安全校验。默认使用 `gpt-5.5` 处理复杂代码推理，也支持切换到更低成本模型以控制 Token 成本。预计每日可处理数百个 PR，消耗约 300-1000 万 Token，可将代码 Review 效率提升 50% 以上。

