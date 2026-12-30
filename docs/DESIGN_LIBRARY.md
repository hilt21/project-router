# 设计方法包

```sh
python -m router packet --project content-studio --mode wechat --task '审校微信稿'   --capability web-search --design-entry draft-review=channel-draft-review
```

[项目阶段绑定](../registry/design-library.json) · [候选验收](qa/design-library.md)

更新时从上游固定提交使用导出工具同步，检查锁和完整活动快照。既有方法及回退边界保留在[设计库接入记录](https://github.com/hilt21/project-router/blob/4483122664cab095bfc9a9647169b3721abce5de/docs/DESIGN_LIBRARY.md)。
