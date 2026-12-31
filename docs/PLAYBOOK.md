# Project Router 操作手册

| 场景 | 操作 |
| --- | --- |
| 配置 Work 项目 | 从[入口列表](../README.md)复制指定频道的入口正文。新任务回执应记录从频道指针实际读取的提交。 |
| 检查某条路由 | 在相应提交运行 `python -m router packet --project PROJECT --mode MODE --task TASK --capability CAPABILITY`。 |
| 按计划摘读本地技能 | [技能地图](SKILLS_MAP.md#按计划摘读本地技能)中的 `skill-index` / `skill-read`；不能替代完整 packet。 |
| 核验产物 | 执行包的 `delivery_checks` 列出本轮可运行的 CLI 检查。用 `python -m router COMMAND --help` 查看输入。 |
| 纠正反复出现的偏差 | [反馈](../feedback/README.md)记录观察、期望和复现证据。可判定的反例进测试。 |
| 更新版本 | 按[发布步骤](RELEASING.md)创建不可变记录，验收后更新相应频道。 |

```mermaid
flowchart TD
  Entry[项目入口] --> Pointer[频道指针]
  Pointer --> Checkout[固定源码提交]
  Checkout --> Plan[按模式编译计划]
  Plan --> Action[宿主执行]
  Action --> Evidence[产物与回执]
  Evidence -->|发现复发问题| Fix[回归与候选发布]
  Fix --> Pointer
```

[既有稳定版完整图解](https://github.com/hilt21/project-router/blob/4483122664cab095bfc9a9647169b3721abce5de/docs/PLAYBOOK.md)
