# 任务范围与完成验收

宿主在产出前把本轮范围单独保存为 scope.json，放在产物目录之外，由宿主保管。范围来自用户请求和有效上下文。执行者不能用交付文件反推要求。路由检查信任宿主提供的范围，无法验证用户原意或替代真实授权。

所有 complete 回执都要绑定相同的 run_id、project_id、mode 和 snapshot_sha。使用干净的固定提交核对实际读取的文档和摘要。按阶段调整[双渠道示例](../templates/content-scope.example.json)，用真实身份替换示例值。

- 内容交付按 channels 各自指定要求。draft 默认要求微信标题和各渠道正文。仅需正文可设 title 为 false。选题填 title_candidates，可指定 topic_count。图片按顺序指定 image_id、purpose、可选 aspect_ratio，技术图片另需 panels 数组逐项列出 source 和 locator。自定义 body_range、拼版 layout 同步记入范围。来源型评论设 evidence_copy 为 true。
- curate 指定 publication 和 source。source 包含 reading_id 与 expressions，见[交互样例](../templates/reading-source.example.json)。无法恢复、排除或部分恢复需在源项指定 allowed_gap，静态降级需 allow_static。落位项提供 display 证据和目标文件 artifact_sha256。可执行交互还需 behavior 证据与源项 probe。当前自动验收支持可信自包含 HTML 的带标签下拉框与同步文字结果。其它控件保留部分验收，另列实际观察。
- 科研指定 research_id。pipeline 的最终交付使用 submission 阶段材料清单。投稿条件见[科研说明](ACADEMIC.md)。

有领域检查时，scope.delivery 指定产物根目录内的相对文件名，分别对应内容记录、交接记录或科研材料清单。回执 artifacts 列出该文件的 path 与 sha256，verification 使用路由声明的领域检查名，evidence 包含该路径。完成验收会重新运行相应检查。无专项检查的模式只核对身份、路由来源和回执结构。

```sh
python -m router content-check out/delivery.json --scope scope.json --artifact-root out
python -m router receipt-check receipt.json --scope scope.json --artifact-root out
```

有交互时安装 Playwright 并明确提供可信 Chromium 可执行路径。仅在隔离环境对可信页面运行。交互的完成回执也需要相同的 --browser 参数。

```sh
python -m router reading-check out/handoff.json --source source.json --draft-only --artifact-root out --accept --browser /path/to/chromium
```

无独立范围的旧记录仅供结构检查。旧 complete 回执按原 SHA 复核，迁移前补齐真实范围和证据。feedback-draft 用 --task-scope 传入任务范围。缺少必要工具或证据时标 partial，报告具体缺口。合同检查不判定来源真实性或实际发布状态。
