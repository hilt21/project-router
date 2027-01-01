# Skills Map 维护决策复核

2027-01-01，复核 [PR #31 初版](https://github.com/hilt21/project-router/tree/81e493bcae75c16fbbfd6f56563ea134201625f4)。维持手动复审。当前 14 项中，7 项需要查看，只有科研会话启动依赖需要立即补入监测范围。此次不更新审阅版本、不安装或加载候选。

## 能否信任清单

从 [设计原则](../DESIGN_PRINCIPLES.md)、[项目目标](../PROJECT_GOALS.md)与[实验约定](../EMPIRICAL_RESEARCH.md)出发，要求所有条目都有去向，已声明范围内不漏关键变化，证据不全时不得判定无变化。复核采用另一路径取证及单独判据，同一执行者已见首批结果，未做独立人员盲审。

| 初版问题 | 复现与后果 | 修正与反例 |
| --- | --- | --- |
| 同一提交的文件记录互相矛盾 | 保持提交不变，将 to-spec 设置指南的观测值改回旧 blob，初版给出范围内无变化 | 逐路径核对审阅提交及提供的上次提交。已知值冲突标为未知，允许真正的新提交回到旧内容 |
| 重复字段静默覆盖 | 同一对象先写归档再写未归档，后值掩盖前值。前次快照为 null 也被忽略 | 重复键、空输入、缺少时区的时刻均报错。浮点仓库 ID 不作有效身份 |
| 监测边界漏项 | 逐项阅读科研路由变更后，沿引用找到 [SessionStart 配置](https://github.com/Imbad0202/academic-research-skills-codex/blob/d6cf0d8b29a7de56dad4bee84e75cfdff0028f3a/skills/academic-research-suite/ars/hooks/hooks.json)及其[启动脚本](https://github.com/Imbad0202/academic-research-skills-codex/blob/d6cf0d8b29a7de56dad4bee84e75cfdff0028f3a/skills/academic-research-suite/ars/scripts/announce-ars-loaded.sh)。配置未变，脚本已变 | 补入两个路径。最初科研条目已入队，文件差异从 9 增至 10。未运行脚本，未认定权限已经扩大 |

## 两批公开数据

- [当前批次](../../evals/skill_watch/2027-01-01-expanded.json)由只读采集器直接读取 7 个仓库。首次运行覆盖 78 个去重路径，结果与[原样本](../../evals/skill_watch/2027-01-01.json)一致。修正后再次运行，覆盖 80 个路径、86 条关联。另经 GitHub 按提交和路径复读审阅版和观测版。复核口径是路径、blob 或缺失状态。科研来源的仓库差异列表只返回 300 项，不能由该列表推断其余文件未变。
- [历史批次](../../evals/skill_watch/2027-01-01-parents.json)对每个当前提交取第一父提交，按这 80 个路径另外取证。身份和归档字段沿用观测日元数据，日期指取证日。该批可能早于审阅版，不表示可升级版本。两个批次高度相关，不能当成两次独立的真实用户试验。
- 确定复审范围时逐项核对实际变更、关联文件和许可缺口。用[单独记录的判据](../../evals/skill_watch/replay.py)核查 CLI 输出。判据在读过材料后整理，只用于回归。入口或关联变化需审阅，缺失路径或未核实的许可需核查，无差异仅代表本次范围。

| 批次，每批 14 项 | 提交变化入队 | 入口变化入队 | 按监测范围入队 |
| --- | --- | --- | --- |
| 当前 | 13 项，多列 6 项 | 5 项，漏 2 项 | 7 项，范围内无漏项 |
| 第一父提交 | 11 项，多列 4 项 | 5 项，漏 2 项 | 7 项，范围内无漏项 |

两种窄筛选都要关注边界。只查入口会漏掉下表的 to-spec 和文档共创。只查固定清单也无法主动发现新增的传递依赖。历史批次中，调试指南尚未变化，anatomy 相对已审阅版缺少四个打印相关文件，需核实版本先后。两批入队数量相同，条目不同。

## 本次维护决定

| 条目 | 证据与处置 | 再评估条件 |
| --- | --- | --- |
| ars-research-reference | [主张核验](https://github.com/Imbad0202/academic-research-skills-codex/blob/d6cf0d8b29a7de56dad4bee84e75cfdff0028f3a/skills/academic-research-suite/ars/academic-pipeline/references/claim_verification_protocol.md)细分引文版本与不可核验情形。保留设计参考，单独评估此机制 | 以预印本与期刊版结论不同、指定版本不可读两题检验本地主张账本 |
| matt-to-spec | [设置指南](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/setup-matt-pocock-skills/SKILL.md)调整术语表及工单配置。保留只写草稿的边界 | 用只写规格的任务检查是否发生额外写入或建单 |
| anthropic-doc-coauthoring | 指定许可路径在两个固定版本均未取到，保留未知 | 核实适用条款前不复制或分发。路径缺失本身不能判定许可状态 |
| matt-tdd | [新增关于测试替身偏差的说明](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/tdd/SKILL.md)。保留候选 | 用替身通过但真实接口拒绝的案例比较现有检查 |
| humanizer | [编辑规则](https://github.com/blader/humanizer/blob/4440bf266fc1958ed52729e830c0c9139f6dbfc3/SKILL.md)重写，新增测试材料。暂缓换版 | 对英文技术稿盲评事实、数字、术语和人工返工 |
| superpowers-debug | [调试说明](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/systematic-debugging/SKILL.md)和两个示例变更。暂缓换版 | 出现真实等待条件或边界校验错误后再验证 |
| matt-retro | [引用写作技能的方式调整](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/retro/SKILL.md)，低优先级 | 复盘任务重复失败时再审 |

其余七项为 superpowers-verify、anthropic-frontend、anthropic-webapp-testing、anatomy 及三项 pstack，当前范围内无变化。过往摘要试验不改变原生调用状态。

## 复算和限制

```sh
python evals/skill_watch/replay.py
python -m unittest tests.test_skill_watch tests.test_skill_governance
```

比较的是三种筛选规则。旧地图和新清单对真人判断质量与分钟数的影响仍未知，不能将少列的条目换算成节时比例。按[维护手册](../SKILLS_MAP.md)另取未见过的任务进行计时，不用本页已公开答案的案例做盲测。保留原查询方式，不开启定时更新。
