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
