# 内容创作

用 `plan --project content-studio --mode wechat|linkedin|dual` 核对所选渠道。用 `content-check DELIVERY.json` 检查成稿和图片记录。

基于来源的编辑稿可加 `--evidence-copy`，按正文位置核对观察、编辑判断和范围限制。具备实际图片文件时，可传入 `--artifact-root` 核对摘要。

每张图必须声明 `purpose`。用 `technical-evidence` 标记承担技术或数据论证的图片，逐面板填来源、定位、方法与核验标准。生成记录标为 `passed` 时，每个面板都要记录通过的事实核验和最终图核验及各自证据。仅供视觉装饰的图片使用 `decorative`，走通用图像检查，省略 `technical_panels`。

旧记录迁移时保留 `schema_version: 1`，逐图确认用途。旧 `technical` 字段可删除，保留时须与 `purpose` 一致。规划阶段的最终图核验保持 `unknown`、`not-run` 或留空。合同通过代表记录满足检查，实际图像和原始来源的一致性需要独立核对。生成示例中的证据和摘要为合成占位。

[图片记录 Schema](../templates/content-delivery.schema.json) · [规划示例](../templates/content-visual-plan.example.json) · [生成示例](../templates/content-image-generation.example.json)

[跨渠道内容探针](../evals/README.md) · [明确选用的设计阶段](DESIGN_LIBRARY.md)

[按任务范围验收](ACCEPTANCE.md)。成稿需要正文，选题用 title_candidates，视觉规划逐图填写 composition、hierarchy、palette、typography 与 exact_text。无文字画面可明确写“无文字”。旧图像记录缺少用途时须人工重新分类。
