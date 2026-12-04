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
