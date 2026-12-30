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
