# 评测分层

`routing.yaml` 保留二十个基准案例，内容调用随 schema 2 迁移为显式平台选择；`academic-routing.yaml` 有十八个科研案例，`content-routing.yaml` 增加十个内容案例。它们验证确定性项目路由、显式模式、能力缺失和错误处理。`python -m router eval` 读取所有 `*routing.yaml`，不调用模型，不证明文案质量或 skill 实际执行。

单元故障测试覆盖断链、循环、路径越界、跨项目引用、锁文件漂移、证据误报和版本回滚。

独立 agent 探针使用原始输入材料和 skill 文件，在不泄露预期答案的条件下检查实际产物。探针结果单独记录。真实 Work 端到端测试按 docs/WORK_ACCEPTANCE.md 执行。

候选版需要与旧版使用相同输入比较，并加入反例。关键约束可以选择项目独有、可观察的要求，以减少模型常识造成的归因混淆。小样本通过不代表所有表达都可靠。

内容创作的 DHH 历史任务保留旧版与候选版各一次独立云端产物，另有 LinkedIn 仅正文任务，见 [manifest](probes/content-dhh/manifest.json)。`python evals/check_content_replay.py` 只核对文件摘要、执行包身份、正文长度与两图画幅。来源支持、Hook 兑现和推断边界由主 agent 结合原文审查，结果见 [内容验收](../docs/qa/content-pipeline.md)，不计为人工验收或传播效果证据。

科研的两项合成任务探针见 [manifest](probes/academic/manifest.json)，保留源 SHA、输入、输出摘要与逐项观察。使用新上下文的原生子任务执行，未建立跨模型独立性；主 agent 回读产物进行有边界的语义判断。没有无 skill 对照，因此不能把结果归因为 skill 的净增益。

`probes/check_artifacts.py` 验证已保存探针输入、完整执行包和输出的摘要，以及原有内容长度约束。它不重新执行模型，不把词匹配或完整性检查记为语义正确性。source_sha 是生成执行包时的本地 Git 提交，published_equivalent_sha 是文件树完全一致的 GitHub 提交。可直接使用保存的 packet 和 input 复现任务；从公开等价提交重新编译时核对文档摘要，提交身份元数据随公开 SHA 更新。

`python evals/run_academic_lifecycle.py` 在临时目录内执行十二个合成生命周期场景，每次检查都通过新的 Python 进程调用真实 CLI。覆盖失败发现、材料修改、旧审查过期、新证据复核、跨进程读取、研究隔离、模拟频道变化和最终登记门槛，并检查调用前后文件摘要相同。它不使用真实 Work 项目或私有仓库，不证明聊天上下文恢复或真实论文效果。可用 `--output PATH` 保存结构化轨迹。

### Skills Map 发现评测

运行 `python evals/check_skill_discovery.py`。独立的 [22 个固定查询](skill-discovery.yaml) 与[旧版非空结果](skill-discovery-baseline.json)通过用例文件摘要绑定。按原顺序比较历史 find、当前目录 find 和 suggest。输出按 CLI 的 JSON 编码计算 UTF-8 字节。不得通过更新历史观测消除回归，新增样本应另增版本并保留旧集。执行 `python -m unittest tests.test_disclosure` 可同时验证摘读与失败边界。见[限定结论](../docs/qa/skill-disclosure.md)。
