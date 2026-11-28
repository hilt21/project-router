---
name: verify-delivery
description: Verify a substantive workflow's delivered result against observable evidence. Use before final delivery of research, content, or project work; skip casual conversation and tiny factual answers.
---

# 交付证据检查

用当前请求的完成条件检查实际产物。按风险选择必要验证，避免为小改动增加无意义步骤。

将证据分为工具回读、产物检查、人工确认、模型自述。仅凭模型自述不能标记通过。缺少证据时记录 unknown 或 not-run。

核对事实来源、数据时间、约束、篇幅、引用和剩余工作。未运行的候选项目保持“未实测”。读取了 skill 只能证明读到了文件，不能单独证明执行正确。

**多图交付验收**：用户要求 N 张独立图片时，对照清单逐一检查 `image_id`、实际独立生成调用、独立画布及文件、目标画幅、对应主题、文字清晰度与可访问路径。拼版、长图或多主题画布的裁切件一律不计入独立生成数量，文件重命名也不改变来源。仅当每张均有可核查的实际输出且符合约束时，才能报告 N/N 通过；无法核验的条目标为 `unknown`，未成功的标为 `failed`，交付状态须据实标为 `partial` 或 `blocked`。用户明确请求单张拼版时按该请求验收，禁止误套独立单图规则。

**技术视觉证据验收（仅 content-studio 的证据型技术图片）**：独立核对正文事实和最终图片中的证据模块。检查视觉元素与原始 Figure / Table / Section 的映射、机械几何及拓扑、失效与修复位置、实验变量、数值及单位、坐标比例与阈值、图注与来源、示意和编辑推断的标记。核对原图使用权限（如直接引用）；精确数据图表需有程序化绘图产物及源数据比对证据。对最终合成图重新检查，不能以提示词、模型自述或数据表正确替代实际视觉检查。错误标为 failed，无法核对标为 unknown；任何必要证据模块非 passed 时，该图不得计为通过或可发布，应修正、移除或交付明确标记的待审草稿。普通装饰图不适用此专项门槛。

写操作需要成功响应和必要回读。没有工具确认，不能声称文件已保存、Issue 已创建、图像已生成或内容已发布。

先交付结果。复杂任务附紧凑回执：项目 ID、源 SHA、实际已读 skills、验证证据和未验证项。完整机器回执使用源快照中的 templates/receipt.example.json，按 docs/PROTOCOL.md 解释。

出现真实偏差、用户纠正或已验证且可能复发的问题时，再读取 capture-router-feedback。不要用每次运行的自评分替代真实反馈。
