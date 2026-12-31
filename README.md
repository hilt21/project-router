# Project Router

用 Git 提交分发 ChatGPT Work 项目的工作流。把相应入口中 YAML 元数据后的正文复制到项目设置。

| 项目 | 入口 |
| --- | --- |
| 新项目脑暴 | [stable](bootstrap/new-project.md) |
| 内容创作 | [stable](bootstrap/content-studio.md) |
| 学术研究 | [preview](bootstrap/academic-research.md) |
| 交互式伴读与整理 | [reading-preview](bootstrap/interactive-reading.md) |

[操作手册](docs/PLAYBOOK.md) · [发布与回滚](docs/RELEASING.md) · [Skills Map](catalog/skills/README.md) · [文本审计与盲测](evals/context_audit/REPORT.md)

```sh
python -m pip install -e .
python -m router validate
python -m router --help
```

[交付验收](docs/ACCEPTANCE.md) · [内容](docs/CONTENT.md) · [伴读](docs/READING.md) · [科研](docs/ACADEMIC.md)

[个人自定义指令](custom-instructions/README.md) 独立保存 ChatGPT、Codex、计算机全局 AGENTS.md 和 dot 的版本、审计、回放及回滚方法，不进入项目执行包或频道发布。

[技能渐进式披露设计与验收](docs/SKILL_DISCLOSURE.md) · [pstack 上游调查](docs/PSTACK.md)

## 如何改进 Project Router

| 要做的决定 | 查阅 |
| --- | --- |
| 两个方案各有代价，优先保留什么？ | [设计原则](docs/DESIGN_PRINCIPLES.md) |
| 这项改动要改善哪个结果，哪些能力不能退化？ | [项目与子系统目标](docs/PROJECT_GOALS.md) |
| 怎样用最小实验判断新想法是否值得采用？ | [实证研究方法](docs/EMPIRICAL_RESEARCH.md) |
