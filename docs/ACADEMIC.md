# 科研记录与验证

使用 `python -m router plan --project academic-research --mode MODE --task TASK --capability github-read` 检查当前阶段依赖。模型可以审阅问题和证据，作者决定是否投稿。

```sh
python -m router academic-check PASSPORT.json --research-root DIRECTORY --research-id ID --snapshot-sha SHA
```

[材料记录模板](../templates/academic/README.md) · [科研生命周期证据](qa/academic-lifecycle.md)

在首份完整稿和最终修订稿上分别追加 `--submission`。submission 阶段自动启用相同检查。只有 `eligible-for-human-review` 表示可交作者审查，普通阶段的一致性检查无法证明投稿条件已满足。
