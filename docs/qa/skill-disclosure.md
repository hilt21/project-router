# 渐进式披露首轮验收

2026-12-30 · 本地 Python 3.12.16 / PyYAML 6.0.3 · [设计](../SKILL_DISCLOSURE.md) · [复现命令](../SKILLS_MAP.md)

## 观察与解释

[设计先行](https://github.com/hilt21/project-router/commit/0cb7ea92e8b8e6482de6f4c7d5b79fe93aee00f2)，随后[固定 22 个合成查询与基线](https://github.com/hilt21/project-router/commit/e0131b58fb2fd74819aeb2a368986aad1e254f4e)。原始版本 560402e 的 222 个文件逐一核对 Git blob，重建的 Git 树为 fd9a295c5279f03b06d6b854b5420ed6ae43a2d5，与 GitHub 一致。本地验证提交的身份不同。旧版 CLI 独立重跑所有查询，非空记录与基线一致。

运行 `python evals/check_skill_discovery.py`。16 个正例共要求 20 个条目，6 个负例预期空集。完全匹配按每个查询的 ID 集合计分。

| 目录和算法 | 完全匹配 | 查准率 | 召回率 | 负例误报 |
| --- | ---: | ---: | ---: | ---: |
| 原 11 条，find | 10/22 | 6/6 | 6/20 | 0/6 |
| 扩至 14 条，find | 10/22 | 6/6 | 6/20 | 0/6 |
| 同一 14 条，suggest | 22/22 | 20/20 | 20/20 | 0/6 |

默认上限 3，实测最多 2 条、653 字节。16 次有结果的摘要输出合计 7,359 字节，逐个 show 同样 20 条记录合计 39,130 字节。比较包含 JSON 封装成本。若每项都读详情，还会增加摘要开销。只有按需跳过部分详情才可能节省上下文。

这些样本用于设计触发词，结果只能作为回归基线。额外改写暴露了复数和否定问题。添加复数短语、近邻否定处理及回归后，“Find implicit state machines”命中领域建模，“今天不上线，只改简介”返回空集。口语“看看生产环境是否真的修好了”仍漏选交付验证。匹配器缺少通用语义理解。不要据此声称自然语言任务达到 100% 召回。

## 真实命令与隔离

* `python -m router.catalog check` 和 `render --check` 核对 55 个来源、14 个精选条目。三条 pstack 记录只保存人工摘要、版本与阅读证据。源码入口、脚本和外部自动化没有进入活动注册表。
* 分进程调用 skill-index 与 skill-read，在 academic-research / math 下只列 verify-delivery、audit-mathematical-rigor。后者回读 SHA-256 为 0db0fd3ffcea8fc39b3faf738d9ed642b50c30b67e8eba53fa92f79ad3bb80ce。相同指纹请求 pstack-domain、write-academic-manuscript 均被拒绝。
* `python -m unittest tests.test_disclosure` 还覆盖跨项目、未就绪、规则漂移、锁变化、编译后内容变化、错误输入、查询上限与筛选。
* 使用旧版检出作为共同输入运行 `python evals/compare_compiler.py ../before`，194 次 plan 和 packet 对照的退出码、标准输出和错误输出全部相同。另执行锁检查、静态校验、60 条路由评测、已有探针和内容产物检查、12 个科研生命周期模拟及完整单测。

## 未验证

未运行模型 A/B/C/D 对照、新建 Work 对话、长期任务恢复或人工可用性试验。没有测量真实 token、交付速度、人工干预或上游方法的独立收益。保留候选状态，未更新发布频道。

## 与 #23 集成

上面的两项技能清单、摘要和 CLI 对照属于原始 P1 基线。合入 #23 后，math 模式只选择 audit-mathematical-rigor；原 verify-delivery 已移除，交付检查由路由的 delivery_checks 和验收入口承担。不得为摘读功能恢复已移除技能或旧文档。集成回归使用最新 main 作为共同输入。
