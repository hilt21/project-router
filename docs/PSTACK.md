# pstack 上游调查与引入边界

调查基线为 [cursor/plugins 固定提交](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack)，GitHub repository ID 为 1140229822。[插件清单](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/.cursor-plugin/plugin.json) 标明 0.15.51，子树为 defc4895e1ba72b7192d051a9560ee9d0c6ad363。[pstack/LICENSE](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/LICENSE) 为 MIT。首批只记录原创摘要与来源，不分发上游实现。

## 目录核对

按固定树中路径计数。直接技能有 60 个，另有 Benny 自动化下的 3 个 SKILL.md 和 poteto-mode 下的 22 个 playbook。已取回这些文本并比对 Git blob，逐项语义审阅仅覆盖精选条目。此版没有 design-principles、project-goals 或 empirical-research 三个同名直接入口。

[poteto-mode](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills/poteto-mode/SKILL.md) 用情境指向叶子原则和操作手册，还引用 worker、Cursor 工具和其他插件。直接移植总入口会引入宿主假设与额外工作方式。单条原则可独立研究。上游显式调用限制保留为审阅依据，本地发现不触发上游调用。

| 首轮研究问题 | 叶子或资源 | 处置与边界 |
| --- | --- | --- |
| 互斥标记产生非法状态 | principle-model-the-domain | 候选。评估能否减少分支，普通局部判断保留简单实现 |
| 崩溃重试导致重复副作用 | principle-make-operations-idempotent | 候选。用部分写入、重放及恢复检查最终状态 |
| 同样的纠错反复出现 | principle-encode-lessons-in-structure | 候选。可机械检查的规则优先加入测试，主观偏好不自动固化 |
| 复现、验证和 TDD | principle-fix-root-causes、principle-prove-it-works、tdd | 与目录既有调试、验收、测试条目对照，首轮不叠加 |
| 原型、性能与实证调查 | poteto-mode/playbooks 下的 prototype、hillclimb、investigation | 深层参考，先验证需求和测量条件 |
| 自动化、状态图工具和发布 | Benny、statechart/scripts、shipping | 暂缓。脚本、凭据依赖和外部动作须独立审查 |

## 更新方法

先固定新提交，枚举入口、引用和许可证的增删，按 blob 对照改动。对入选叶子读取完整文件，复算内容 SHA-256，同步条目和来源证据，生成地图并回放。不能仅凭插件版本号复用旧评价。详见[设计和验收](SKILL_DISCLOSURE.md)。

## 固定版本入口索引

按路径做初筛，分类为维护者判断。下表保留上游目录名，便于按需定位。所有分组共享本文开头的不可变版本。

| 检索方向 | 数量 | 入口目录 |
| --- | ---: | --- |
| [目标与理解](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills) | 7 | `how`、`in-your-own-words`、`interrogate`、`reframe`、`sharpen`、`teach`、`why` |
| [设计、实现与验证](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills) | 11 | `architect`、`benchmark-checklist`、`blast-radius`、`correct`、`create-formal-verification-skill`、`create-verification-skill`、`maintain-formal-verification-skill`、`maintain-verification-skill`、`statechart`、`tdd`、`typescript-best-practices` |
| [编排与自动化](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills) | 7 | `arena`、`automate-me`、`figure-it-out`、`poteto-help`、`poteto-mode`、`setup-pstack`、`swarm` |
| [记录与学习](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills) | 3 | `recall`、`reflect`、`show-me-your-work` |
| [表达、交互与个人习惯](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills) | 8 | `bro`、`ketchup`、`ketchup-video`、`make-bot-ui`、`no-comments`、`no-prose`、`technical-writing`、`unslop` |
| [叶子原则（统一前缀 principle-）](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills) | 24 | `attack-the-premise`、`boundary-discipline`、`build-the-lever`、`encode-lessons-in-structure`、`exhaust-the-design-space`、`experience-first`、`explain-the-number`、`fix-root-causes`、`foundational-thinking`、`guard-the-context-window`、`laziness-protocol`、`make-operations-idempotent`、`migrate-callers-then-delete-legacy-apis`、`minimize-reader-load`、`model-the-domain`、`never-block-on-the-human`、`outcome-oriented-execution`、`prove-it-works`、`redesign-from-first-principles`、`separate-before-serializing-shared-state`、`sequence-verifiable-units`、`subtract-before-you-add`、`test-behavior-not-implementation`、`type-system-discipline` |
| [操作手册](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills/poteto-mode/playbooks) | 22 | `authoring-a-skill`、`autonomous-run`、`autopilot-full`、`autopilot-stack`、`babysit`、`bug-fix`、`eval`、`feature`、`hillclimb`、`investigation`、`multi-phase-plan`、`opening-a-pr`、`pause-safely`、`perf-issue`、`prototype`、`refactoring`、`runtime-forensics`、`session-pickup`、`shipping`、`trace-forensics`、`visual-parity`、`worktree-cleanup` |
| [Benny 自动化](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/automations/benny/skills) | 3 | `reproduce-and-fix-issues`、`setup-benny`、`triage-issue-reports` |

直接入口位于 `skills/<目录名>/SKILL.md`。操作手册按 `skills/poteto-mode/playbooks/<名称>.md` 定位。自动化入口位于 `automations/benny/skills/<目录名>/SKILL.md`。这些路径供审阅者检索，不能据此推导可执行依赖。
