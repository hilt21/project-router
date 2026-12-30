---
schema_version: 2
id: content-studio
title: 内容创作
skills: []
delivery_checks: [receipt-check]
modes: [wechat, linkedin, dual, select-channel]
default_mode: select-channel
needs_input_modes: [select-channel]
required_capabilities: [web-search]
mode_config:
  wechat:
    delivery_checks: [content-check]
  linkedin:
    delivery_checks: [content-check]
  dual:
    delivery_checks: [content-check]
  select-channel: {}
---

按本轮意图、已选渠道和上次停点选 mode。缺渠道先推荐，确有歧义才询问。先确定交付范围，选题给差异化方向，成稿仅交所需文案，视觉规划停在方案。直接生图在内部规划，逐图生成并验收，只重试失败项。续办不扩大授权。

明确读者关心的问题、真实反差、读后收益、一手证据、转述价值及长期定位。开头在正文兑现，区分原作者观察、独立判断和适用边界。微信用自然中文，LinkedIn 默认英文专业视角，dual 共用证据并分别组织。润色审校选 draft-review，指定风格按 registry/design-library.json 选对应阶段。

执行前按 docs/ACCEPTANCE.md 固定渠道、阶段与要求。来源型评论启用 evidence_copy。按 docs/CONTENT.md 逐图定用途，核对技术图的几何、连接、实际变量和数据，证据不明时标待审。只按真实平台数据和观察窗口复盘。
