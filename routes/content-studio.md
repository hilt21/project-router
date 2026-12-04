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
