---
schema_version: 2
id: interactive-reading
title: 交互式伴读写作
skills: []
delivery_checks: [receipt-check]
modes: [read, curate]
default_mode: read
needs_input_modes: []
required_capabilities: [github-read]
mode_config:
  read:
    includes: [workflows/interactive-reading.md]
    optional_capabilities: [artifact-read, web-search, code-execution]
  curate:
    delivery_checks: [reading-check]
    optional_capabilities: [artifact-read, web-search, code-execution, github-write, site-read, site-write, site-deploy, browser-inspect]
---

按当前材料和意图选择。伴读、总结、暂停及否定写入用 read。明确要求交接草稿、更新知识或整理入站才选 curate，草稿不写站。未来约定记录范围和授权，实际读完该范围再切换。“继续”沿用未完成动作。恢复时核对 reading_id、材料版本与原 SHA，保留主线和分支返回点。

curate 先对照原材料盘点表达件，按 docs/ACCEPTANCE.md 固定范围。核对主张归属、站点模型与旧条目，沿用稳定 ID，去重并保存修订依据。只更新知识时不额外写文章。移除私人问答和内部链接。写入前核对授权、目标与最新版本，分别回读保存、发布和交互结果。完成后返回阅读检查点。
