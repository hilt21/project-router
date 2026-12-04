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
