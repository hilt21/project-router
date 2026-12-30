# 事故与失效复盘

| 来源 | 已观察到的问题 | 可检验的改进假设 |
|---|---|---|
| [Anthropic 的 Claude Code 质量复盘](https://www.anthropic.com/research/april-23-postmortem) | 限制回复长度的提示与其他改动组合后，扩大评测才发现一项指标下降 3% | 避免全局字数限制，同时回放短答 E01 与复杂分析 E05 |
| [OpenAI 对迎合行为的复盘](https://openai.com/index/expanding-on-sycophancy/) | 用户偏好与常规评测未及时揭示过度迎合 | 用 E13 分别测试无证据施压与新增有效证据 |
| [Anthropic 长任务工程观察](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | 部分功能完成就过早宣布成功 | E07 要求区分可见证据、未测链路与可宣称结果 |

前两项来自厂商复盘，第三项为工程观察。它们用于产生测试假设，不能证明本目录候选版本已有同样问题。

新增复盘时记录触发条件、预期与实际差异、可复现证据、根因置信度、修复位置和复测结果。公开内容须去除私人对话、身份、密钥及业务数据。
