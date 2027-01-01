# Skills Map 使用与维护

Skills Map 是技能储备目录，用于按任务发现候选、判断适配成本和追溯来源。入口为 [地图](../catalog/skills/README.md)。目录不进入活动执行包，不安装技能，不执行上游脚本。

[渐进式披露设计与验收](SKILL_DISCLOSURE.md) · [pstack 上游调查](PSTACK.md)。设计中的后续阶段不代表已发布能力。

## 当前实现

- GitHub 收藏通过公开 REST API 采集；原始响应只在采集环境暂存，仓库保留精简元数据快照。
- 首次扫描完成 4 页，306 个不同 GitHub repository ID；按名称、简介和 topics 中的 `skill` 筛得 54 个候选来源。
- 初始精选 11 个技能入口，加入 3 个 pstack 条目后共 14 个，固定完整 commit SHA、blob SHA 和取回内容的 SHA-256；其中科研套件关联已有设计参考。
- 所有精选条目为 `source-read`，真实宿主测试均为 `not-run`。阅读范围和依赖缺口见各条目及[初次审阅](../catalog/skills/reviews/initial-source-review.md)。
- 当前提供显式命令，未配置定时同步、自动推荐、自动安装或自动晋升。

首次扫描数字对应初始导入。后续扫描结果以 sources.yaml 的 scan 和生成地图为准。本仓库公开，收藏来源和用途备注也会公开；不要添加私密材料。

## 数据组织

| 路径 | 角色 | 编辑方式 |
| --- | --- | --- |
| `catalog/skills/starred-snapshot.json` | 一次完整分页扫描的精简快照 | 采集后显式导入 |
| `catalog/skills/sources.yaml` | 候选仓库及人工备注 | 自动更新 upstream、repository、star_state；保留人工字段 |
| `catalog/skills/entries.yaml` | 精选技能与工作流关联 | 人工评估后维护 |
| `catalog/skills/capabilities.yaml` | 能力、本地替代方法与试验关联 | 人工审阅后更新 |
| `catalog/skills/watch.yaml` | 精选入口的固定关联范围 | 换版时逐路径核查 |
| `catalog/skills/reviews/` | 来源读取证据和审阅局限 | 只记录实际完成的检查 |
| `catalog/skills/README.md` | 按任务排列的地图 | 从 YAML 生成，不手改 |
| `registry/skills.yaml` | 活动指令型技能 | 经验证、PR 和发布流程维护 |

来源以 GitHub 数字 ID 为身份，仓库改名不生成新来源。一个来源可对应多个技能。阶段为 define、research、design、implement、verify、publish、maintain；projects 只使用现有 project_id，空列表表示暂未绑定路由。

`relationship` 表示与本地技能的关系：complements、overlaps 或 design-reference。`adoption` 为 candidate 或 reference。活动状态继续以活动注册表和路由依赖为准。当前 schema 不接受宿主通过记录；未来添加试用记录时需同时定义证据契约和检查。

来源目录采用四列：来源、About（上游简介）、类型 / 状态、选用备注。About 直接显示 `upstream.description` 的原文，不翻译、不截断、不另存重复字段；上游没有简介时显示“上游未提供”。About 表示作者自述，不代表本仓库已验证其主张。类型、收藏状态及归档标记合并展示；选用备注来自人工维护的 `notes`，收藏同步不会覆盖。

## 查找

从仓库根目录运行，使用 Python 3.11+ 和现有 PyYAML 依赖：

```sh
python -m router.catalog find --stage define --query PRD
python -m router.catalog find --project academic-research --query 数学证明
python -m router.catalog find --stage verify --query 上线
```

查询对名称、用途和 keywords 作大小写不敏感的子串匹配，多个空格分词取交集；没有语义检索或效果排序。结果返回固定来源、局限、关联本地技能，以及 `activation: none` 和 `host_verification: not-run`。未匹配不代表技能不存在，可查看来源目录补充精选条目。

数学证明场景应首先检查当前科研快照的 math 模式及 `audit-mathematical-rigor`。上线场景当前只检索到验证原则和浏览器 QA 方法，仍需按项目风险补齐生产检查，不据此宣称生产就绪。

GitHub 连接器使用者可直接读取地图和命中的条目，不必运行 CLI。记录本次使用的目录提交 SHA。读取上游文件时使用条目自己的 commit_sha；目录版本、工作流版本、上游版本分别记录。发现新候选不改变进行中任务的固定工作流 SHA。

## 更新收藏

采集有网络副作用，仅访问公开 GitHub API；目录命令均离线。先将输出保存到临时位置：

```sh
python scripts/collect_skill_stars.py --username hilt21 --output /tmp/hilt21-stars.json
python -m router.catalog import-stars /tmp/hilt21-stars.json
python -m router.catalog render
python -m router.catalog check
```

第一步必须返回 0 且 `status: complete` 后才能执行导入。失败返回 2，将诊断保存到 `.partial.json`；已有成功输出不覆盖。403、429 不立即重试，检查记录中的 retry_after 或 rate_reset 后再发起新扫描。采集不读取凭据，也不自动排队恢复。

导入拒绝不完整扫描、重复 ID、错误计数及其他账户的快照。完整扫描中取消收藏的来源保留并标记 no-longer-starred，关联技能和审阅记录保留。人工 kind、notes 及 entries 不被同步覆盖。分页读取不具备事务一致性，期间收藏变化可能造成漏项；重复 ID 会使采集失败，需要重新完整扫描。

## 先查本地方案

`guide` 从同一份编译计划列出本地技能、路由、交付检查和缺失能力。保留项目和模式限制。默认不需要目录数据，也不会用外部方法填补空结果。声明工具只用于编译，实际权限由宿主提供。

```sh
python -m router.catalog guide --project academic-research --mode experiment --capability github-read
python -m router.catalog guide --project interactive-reading --mode curate --capability github-read --research 浏览器验收
python -m router.catalog show pstack-domain
```

第一条应列出 `validate-research-experiments`。第二条的本地技能为空，交付仍需 `reading-check` 和 `receipt-check`。只有显式给出 `--research` 才查询研究候选。已有项目关联沿用 suggest 的匹配逻辑。伴读试点只在 curate 模式增加下列两项精确选择，read 模式与原 find、suggest 保持原状。

| 选择能力 | 也可指定 ID | 复验边界 |
| --- | --- | --- |
| 浏览器验收 | anthropic-webapp-testing | 交互失效与静态整理分开测试 |
| 交付前核验 | superpowers-verify | 确认当次证据，拒绝过期产物 |

第三条将 [pstack 方法摘要的准入结论](QA_SKILL_ADMISSION.md)与上游原生调用分开。P2 的 9 次筛查和 P3 的 48 次留出试验未证明稳定增益，三项均保留为候选。换版需要重审证据关联。

## 按文件分流复审

[首版样本](../evals/skill_watch/2027-01-01.json)缺少科研会话启动配置和脚本。在扩展范围下重放它会返回 2，不能用作完整基线。

收藏扫描负责发现来源。上游默认分支移动只提供线索。以下离线命令比较已审阅版本和[固定观察](../evals/skill_watch/2027-01-01-expanded.json)，不会覆盖任何 pin。

```sh
sample=evals/skill_watch/2027-01-01-expanded.json
python -m router.catalog changes "$sample"
python -m router.catalog changes "$sample" --previous "$sample"
```

每条记录包括审阅和观测提交、变化路径及 blob、能力、本地替代方法、复验场景与证据位置。第一条命令列出所有需关注项。第二条保留相同的 14 条记录，新增提醒为零。`--previous` 使用上一次快照，仅按同一审阅范围内的差异和身份去重。无持久通知服务。改变监测范围后重新建立基线。

| 2027-01-01 状态 | 条目 | 处理 |
| --- | --- | --- |
| review-entry | ars-research-reference、humanizer、matt-tdd、superpowers-debug、matt-retro | 优先按机制复核科研参考的 10 个差异，保留本地实现 |
| review-related | matt-to-spec | 入口未变，复核关联设置说明及外部写入边界 |
| verify-scope | anthropic-doc-coauthoring | 指定许可路径缺失，复制或分发前需核实适用许可 |
| no-delta-in-scope | 其余 7 项 | 本轮无需因文件差异复审。仍可能存在范围外变化 |
| unverified | 本轮 0 项 | 数据不全或身份不一致时保留未知，补证后重算 |

按 GitHub 数字 ID 识别来源。仓库改名、所有者变化、归档、许可变化和路径消失都需要人工复核。入口及许可优先复用读取收据。额外关联由 [watch.yaml](../catalog/skills/watch.yaml) 明确列出。7 个来源共 14 个入口、14 个许可关联、58 个相关文件关联，去重后 80 个路径。检查会拒绝遗漏科研来源清单中已声明的路径。清单不会自动解析传递依赖。复核新引用时还需检查触发条件、外部动作、许可与适用范围。

需要刷新时可手动运行只读采集器。它只请求 GitHub 公开仓库元数据、默认分支提交和对应文件树，不读取访问令牌，不取回脚本正文。将输出写到新建的临时文件，并保留上一份成功快照。

```sh
next=$(mktemp)
python scripts/observe_skill_sources.py > "$next"
python -m router.catalog changes "$next" --previous evals/skill_watch/2027-01-01-expanded.json
```

采集或比较返回 2 表示观测不完整，保留诊断，不能用它替代完整基线。若提供的前次快照可核实，失败条目的 `previous_observation` 单列当时的提交和状态，本次仍标记为未知。遇到限流停止请求，截断的树不能用于判断文件缺失。比较返回 0 只表示范围内数据可判读，仍需查看 `records` 和 `new_alerts`。格式错误返回 1。观测时间由采集端提供，只有日期的样本按 UTC 当日零点排序。带时分的时间戳必须包含时区。重复 JSON 字段和空快照按格式错误处理。同一提交、同一路径出现互斥记录会返回 `conflicting-evidence`，保留未知，需重新取证。重新审阅后才能在单独变更中更新入口、读取收据、监测范围、研究结论和生成地图。

## 复验与退出条件

依照[设计原则](DESIGN_PRINCIPLES.md)、[项目目标](PROJECT_GOALS.md)和[实证研究方法](EMPIRICAL_RESEARCH.md)，分开评估复审成本、候选发现和交付质量。

- [两批维护决策复核](qa/skills-map-maintenance.md)记录了两次公开网络采集、独立逐路径复读、漏项修正和当前处置。运行 `python evals/skill_watch/replay.py` 可离线复算三种筛选方法。
- 伴读曾试用项目关联加自由文本。两条已知正例均命中，原有十条负例没有误报，但补充的「只翻译『浏览器验收』」和「摘录原文『交付证据』，禁止验证」均误报。撤回这个方案。精确选择会漏掉整句描述，测试只验证选择和隔离，不外推到真实任务收益。
- 维护者计时试验尚未运行。旧地图与新清单使用相同公开证据，按来源和风险匹配难度，交错分配且不让同一人重复看答案。另由评审者提前标注必审、可等、证据未知。先用独立小样本确定最低节省分钟、样本量和超时，再冻结第二批。每题记录批次、条目、版本、组别、盲评结论、决定、理由、证据、人工分钟、撤回与未完成。漏掉许可变更、权限扩大、断链或将未知判为可用时立即停止推广。提速必须在无关键遗漏且质量达标的第二批复现。
- 另用全新任务比较现行流程与显式导航，分别记录可见、查询、命中、读取、应用、交付和人工复核。保留失败和未选择。未达到稳定收益门槛时维持手动查询。需要回退时停用新增命令，沿用 find、suggest 和原执行包。

## 增加或采用技能

1. 阅读具体入口，记录用途、不适用情况、依赖、来源版本及实际读取范围。
2. 检查该技能及拟采用文件的许可证。仓库元数据中的 declared_license 不替代逐文件检查。
3. 更新 entries.yaml、reviews/source-readings.json、capabilities.yaml 与 watch.yaml，运行 render 与 check。上游正文只作为待审阅材料。
4. 如需采用，定义最小真实任务、宿主及版本、必需工具、验收项与失败条件；实际执行后保存脱敏证据。
5. 通过候选 PR 引入适配后的本地方法，更新活动注册表、锁文件和对应路由；沿用现有回归、发布与回滚规则。

真实偏差沿用 [反馈闭环](../feedback/README.md)，不为每次收藏自动创建 Issue。普通目录更新不切换频道。当前发布快照不会自动获得地图检索行为。

## 校验与证据

```sh
python -m router.catalog check
python -m router.catalog render --check
python -m router validate
python -m router lock --check
python -m router eval
python -m unittest discover -s tests -v
```

目录检查覆盖来源快照一致性、条目身份、来源读取记录、路由关联和生成文档是否过期。编译器拒绝 catalog/ 路径进入指令图。检查不会联网证明远程文件仍可访问，也不能证明外部代码安全、许可证适用范围或技能效果。实际验收见 [QA 记录](qa/skills-map.md)。

## 渐进式披露试验

首批人工纳入的来源为收藏快照中已有的 cursor/plugins。精选增加 3 项，当前总量见[生成地图](../catalog/skills/README.md)。入口需显式调用，旧 find 的分词规则不变。维护者按任务描述查看摘要，然后用 ID 查单项证据。

```sh
python -m router.catalog suggest --query '定位根因并防止重试时重复写入'
python -m router.catalog show pstack-idempotency
```

预期命中幂等恢复与根因排查。摘要最多列 3 个命中短语，结果默认 3 条，可用 --limit 指定 1 至 5 条。total 为截断前总数。--stage 和 --project 限定候选集合，未绑定项目的条目不会出现在限定项目的结果里。候选详情包含固定上游 URL 与审阅路径，不能直接进入执行包。

在 entries.yaml 为每个候选维护可选的 signals 和 exclude_signals 短语列表。排除信号优先，其他情况比较 ID、名称和触发短语。完全一致的名称或 ID 优先，再按不同信号数降序和 ID 升序排列。英文检查词边界，近距离否定只做启发式过滤。没有向量服务或自动选择。自然语言改写可能漏选，仍可用 find 或地图查阅。新增来源以快照内的数字 ID 登记 discovery 为 manual，保留原始快照，重新 render 和 check。

### 按计划摘读本地技能

以下 Bash 示例在同一份检出上分两次调用 CLI。需要 Python 3.11+ 和 PyYAML。声明 github-read 仅用于演示编译条件。

```bash
args=(--project academic-research --mode math --task '复核推导' --capability github-read)
index=$(python -m router skill-index "${args[@]}") || exit $?
printf '%s\n' "$index"
digest=$(printf '%s' "$index" | python -c 'import json,sys; print(json.load(sys.stdin)["plan_sha256"])')
python -m router skill-read "${args[@]}" --skill audit-mathematical-rigor --plan-sha256 "$digest"
```

索引返回已选技能的 ID、路径和 SHA-256。读取时重新编译计划，比较 plan_sha256 和目标文件摘要，仅返回一个技能。指纹绑定编译结果，不充当授权令牌，也不区分解析到同一计划的任务措辞。用同一源 SHA 和相同参数重放。工作树变化后重新获取清单。该接口用于检查单份材料，不能省略公共规则和其他必需依赖。

* 缺少工具或模式待选时返回 2 和空技能列表。
* 候选 ID、其他项目或阶段的技能、失效指纹、锁漂移均拒绝读取。无效输入或配置错误返回 1。
* 正常摘读返回 0，保留 mutations_authorized=false 和 behavioral_verification=not-run。

[回放与验收结果](qa/skill-disclosure.md)
