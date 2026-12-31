# 个人自定义指令

本目录保存可手动复制的个人设置和评审依据。它与项目路由、频道发布、运行中的设置相互独立。无需修改项目入口。打开目标版本，选择 GitHub 的 Raw 或复制原始文本，完整复制正文，保留 Markdown 标记。切换前先私下备份当前配置。

## ChatGPT · Chief Thinking Coach

| 版本 | 状态 | 选择依据 |
|---|---|---|
| [v1.0](chatgpt/v1.0.md) | Baseline | 使用者提供的原始版本，保留详细行为偏好，用作回放对照 |
| [v2.0](chatgpt/v2.0.md) | Candidate | 优先试验。用原则替代重复清单，加强问题选择、信息价值与实证验证 |
| [v2.1](chatgpt/v2.1.md) | Candidate | 精简实验。测试省略方法细节后能否维持判断质量与个人偏好 |

三份文件各自完整，任选一份。编号表示文本版本，不能据此判断已启用版本。暂无对照评测结果。

## Codex · Autonomous Task Owner

| 版本 | 状态 | 选择依据 |
|---|---|---|
| [v0.0](codex/v0.0.md) | Baseline | 使用者确认的空设置。零字节文件，恢复时清空 Codex 自定义指令栏 |
| [v1.0](codex/v1.0.md) | Candidate | 优先试验。明确目标、授权边界、故障恢复、实际验收与交付证据 |
| [v1.1](codex/v1.1.md) | Candidate | 精简对照。检验减少细节后能否保持自主交付与回归保护 |

只选一个版本。空基线仅指 Codex 个人指令栏为空，其他宿主规则与仓库约定仍可能生效。归档不授予权限，也不修改实际配置。参见 [Codex 回放方案](evaluations/codex-cases.md)。

## 计算机全局 AGENTS.md

[六个版本与审计索引](agents-md/README.md) · [v3.1 候选正文](agents-md/v3.1.md) · [模型筛查与证据](evaluations/global-agents/pilot.md)

v3.1 将工程概念与触发条件、适用边界配对。两道题的所有组均通过，尚无稳定增益证据。归档不启用全局设置。

## dot · Chief of Staff 与 AI 项目经理

[版本与设计](dot/README.md) · [空白基线](dot/v0.0.md) · [v1.0 完整候选](dot/v1.0.md) · [v1.1 精简候选](dot/v1.1.md)

用户决定目标、审美和验收标准。dot 组织分工、跟进、纠偏与整体验收。[三个真实项目](evaluations/dot/pilot.md)观察到 v1.0 下的委派与撤回行为。[离线筛查](evaluations/dot/replay.md)未区分三个版本。尚无真实宿主版本对照。

## 四个场景的分工

| 设置 | 设计职责 | 归档范围 |
|---|---|---|
| ChatGPT | 认知、判断与表达 | 已收录 |
| Codex | 任务交付与验证 | 已收录 |
| 计算机全局 AGENTS.md | 跨项目工程判断、不变量与质量底线 | 已收录 |
| dot | 长期优先级、跨任务协调、整体验收与注意力管理 | 已收录 |

此表仅描述设计分工，不推定设置间存在继承。全局版本文件与本仓库[根指令](../AGENTS.md)独立。

## 维护与回滚

1. 从[变更记录](CHANGELOG.md)确认比较基线。模型升级或真实失效出现时，先记录可复现的匿名案例及希望改变的行为。
2. 按[实践依据](research/playbooks.md)和[事故复盘](research/postmortems.md)判断改动位置。可通过工具或项目测试解决的问题优先在对应位置修复。
3. 保留旧版，新增独立版本文件。只存允许公开的指令正文。通过 PR 同步更新本表、变更记录和受影响的回归用例（[ChatGPT](evaluations/regression-cases.md)、[Codex](evaluations/codex-cases.md)、[全局 AGENTS.md](evaluations/global-agents/cases.md)、[dot](evaluations/dot/cases.md)）。
4. 根据[评价方法](evaluations/criteria.md)附上结果。明确采纳后标记 Active，记录证据与日期。停用的版本标记 Deprecated，保留历史文件。Active 仅表示维护者确认采用，仓库不检测远端设置。
5. 出现退化时，在相应设置中手动恢复切换前的备份或已知可用版本。新建对话回放失败用例，记录结果。仓库状态变更通过后续 PR 留痕。
