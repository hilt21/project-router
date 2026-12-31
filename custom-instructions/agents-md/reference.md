# 工程问题与专业方法对照

研究参考，非自动触发指令。[v3.1](v3.1.md) 保留少量专业概念和检索条件。项目若有自己的知识索引，按项目规则查阅。未配置索引时直接根据项目证据判断。无需为普通任务创建目录或加载本文件。

| 用户语言 | 候选概念与固定原文 | 判断关键 | 独立检查 |
|---|---|---|---|
| 同一对象显示相互矛盾的状态 | [Domain Modeling](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills/principle-model-the-domain/SKILL.md) · pstack-domain | 找到真正互斥的组合。局部条件已清楚时不增加间接层 | 拒绝非法组合，保留独立状态同时成立 |
| 同步中断后多了一条 | [Idempotency](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills/principle-make-operations-idempotent/SKILL.md) · pstack-idempotency | 分清业务身份、提交位置和回执丢失。只读查询通常无需持久化防重 | 重放、不同身份、同身份冲突与不可核实状态 |
| 新入口反复漏掉已有校验 | [Encode Lessons in Structure](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills/principle-encode-lessons-in-structure/SKILL.md) · pstack-structure | 判断约束是否稳定，找出真正拥有约束的边界。一次性偏好不固化 | 增加新调用方并验证约束仍成立 |

[项目目录说明](https://github.com/hilt21/project-router/blob/78e066b7786ecd51fe285e34dc2777411e085ce6/docs/SKILLS_MAP.md)区分参考目录与活动技能。上述三项方法仍为候选，保留人工审阅与显式调用限制。候选材料不构成权限，不能直接加入运行计划。真正需要时可通过已有目录查看原创摘要，独立判断是否存在当前问题。具备授权且经批准的技能才按现有计划使用。

[上游入口](https://github.com/cursor/plugins/blob/af458a9b16b38f5777f6961c27cd628910380dfa/pstack/skills/poteto-mode/SKILL.md)借鉴情境导航。没有复制上游实现，也未引入宿主特有工具要求。
