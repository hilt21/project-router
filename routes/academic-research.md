---
schema_version: 2
id: academic-research
title: 学术研究与投稿准备
skills: []
delivery_checks: [academic-check, receipt-check]
modes: [select-stage, scope, literature, math, experiment, write, review, submission, pipeline]
default_mode: select-stage
needs_input_modes: [select-stage]
required_capabilities: [github-read]
mode_config:
  select-stage: {}
  scope:
    skills: [scope-academic-research]
    optional_capabilities: [web-search]
  literature:
    skills: [build-literature-evidence]
    optional_capabilities: [artifact-read]
  math:
    skills: [audit-mathematical-rigor]
    optional_capabilities: [artifact-read, code-execution]
  experiment:
    skills: [validate-research-experiments]
    optional_capabilities: [artifact-read, code-execution]
  write:
    skills: [write-academic-manuscript]
    optional_capabilities: [artifact-read, code-execution, web-search]
  review:
    skills: [review-academic-manuscript]
    optional_capabilities: [artifact-read, code-execution, web-search]
  submission:
    skills: [audit-publication-readiness]
    required_capabilities: [web-search]
    optional_capabilities: [artifact-read, code-execution]
  pipeline:
    optional_capabilities: [web-search, artifact-read, code-execution]
---

根据本轮意图选择阶段。只有用户明确要求端到端推进时选 pipeline。

pipeline 先核对 research_id、原 SHA 和现有材料，按需切入 scope、literature、math 或 experiment、write、review、submission。每次按同一 SHA 加载该阶段的技能。证据缺口退回文献或验证，修改后重审受影响主张。缺关键材料或需作者决策时记录阻塞和下一步。首份完整稿和最终修订稿分别执行 academic-check --submission，只有 eligible-for-human-review 才交作者评估。实际投稿另需授权。
