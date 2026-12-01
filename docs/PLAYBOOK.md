# Project Router 操作手册

Project Router 把每个 ChatGPT Work 项目的工作方法保存在 GitHub。你在项目里提出任务，Work 按该项目的入口找到已发布版本，读取这次需要的方法，用实际可用的工具完成工作。仓库里的 Python 命令用于复现路由、检查文件和准备发布。

| 你现在要做什么 | 从这里开始 |
| --- | --- |
| 第一次使用，在 Work 里跑通一个任务 | [首次使用](#首次使用) |
| 选择项目，或了解任务怎样推进 | [四条项目路线](#四条项目路线) · [一次任务怎样加载](#一次任务怎样加载) |
| 判断交付是否完成，或在新对话接着做 | [验收与恢复](#验收与恢复) |
| 在自己的电脑上核对版本、模式和工具要求 | [本地复现](#本地复现) |
| 把一次纠错变成项目的长期改进 | [从纠错到规则改进](#从纠错到规则改进) |
| 修改工作流，与其他 Agent 协作或发布新版 | [维护与验证](#维护与验证) · [发布与回滚](#发布与回滚) |
| 看到报错或遇到与预期不同的行为 | [故障速查](#故障速查) |

## 首次使用

以下用公众号短文走一遍。首次配置只需能读取本仓库的 GitHub 连接。示例任务还需要检索公开来源。使用 Work 的读者可以直接完成这四步，Python 演练在后半部分。

1. **安装项目入口。** 打开内容创作入口，从 `项目 ID：content-studio` 开始复制到文件末尾，粘贴到目标 Work 项目的项目指令并保存。若查看的是源码，跳过顶部两行 `---` 之间的 YAML 元数据。每个项目使用自己的入口。[内容创作入口](../bootstrap/content-studio.md)
2. **在这个项目中新建对话。** 可以直接发送下面这段话。它同时指定了来源、受众、交付物和停止位置。

   > 用 project-router 的公开频道记录作依据，给公众号读者解释「为什么修改已合并到 main，新任务还可能使用旧版」。给我一个标题、150 至 250 字正文和两张独立的 3:4 配图方案。先别生图，也不发布。请在回执中写出实际使用的频道、源 SHA 和已读技能。

3. **检查加载结果。** 预期项目是 `content-studio`，频道是 `stable`，模式是 `wechat`。源 SHA 是 Git 为这版源代码生成的固定标识，回执里的值应与任务开始时频道记录的 `commit_sha` 相同。当前示例的两个技能是 `craft-channel-content` 和 `verify-delivery`。若 Work 只能拿到搜索摘要，先记下读取缺口，再判断哪些工作可继续。[实时 stable 指针](https://github.com/hilt21/project-router/blob/main/channels/stable.json)
4. **按原请求验收。** 标题最多 20 个字符，含标点。本题正文按所选范围检查非空白字符数。两份视觉方案各自说明要解释的问题、画面和画幅。此处交付到方案为止，图片文件和发布链接都不属于本题交付物。版本判断应能追溯到频道文件和对应发布记录。[该版微信规则](https://github.com/hilt21/project-router/blob/fc53b5aa22cb89012d712e88118ca963de7d6fe2/rules/content-wechat.md)

```mermaid
flowchart TD
    Request["用户指定交付物"] --> Version["Work 固定项目与规则版本"]
    Version --> Mode["选择模式并检查工具"]
    Mode -->|可以执行| Deliver["执行任务并核对产物"]
    Mode -->|缺少输入或工具| Partial["完成可独立部分并标出缺口"]
    Deliver --> Receipt["交付结果与回执"]
    Partial --> Receipt
    Receipt -->|补齐缺口或继续修订| Mode
    Receipt -->|发现可复用的纠错| Feedback["进入反馈流程"]
```

例如，接着说“第二张图改成两个版本指针的对照，仍然只要方案”，Work 应在同一任务、同一 SHA 下修订第二份方案。另开一个明确的新任务时，Work 会重新读取该项目的频道。

## 四条项目路线

入口决定新任务读取哪个频道，频道的 `routes` 决定它分发哪些项目。下表按 `main` 提交 `1c72916` 中的四个安装入口核对。版本号用于识别这次示例，每次实际运行以当时读取的指针为准。[实时频道目录](https://github.com/hilt21/project-router/tree/main/channels)

| 想完成的工作 | 项目 ID | 入口指定的频道与核对版本 | 入口正文 |
| --- | --- | --- | --- |
| 调研开源方案，决定选型、MVP 和开发顺序 | `new-project` | `stable` · `v0.1.4` | [新项目脑暴](../bootstrap/new-project.md) |
| 创作公众号或 LinkedIn 内容 | `content-studio` | `stable` · `v0.1.4` | [内容创作](../bootstrap/content-studio.md) |
| 推进研究，检查推导、证据、稿件和投稿准备 | `academic-research` | `preview` · `v0.2.0-rc.2` | [学术研究](../bootstrap/academic-research.md) |
| 交互式伴读，或把阶段成果整理进网站 | `interactive-reading` | `reading-preview` · `v0.3.0` | [交互式伴读](../bootstrap/interactive-reading.md) |

频道和成熟度是两个字段。例如 `stable` 的这份记录将 `maturity` 标为 `preview`。判断某项能力是否经过真实 Work 验证，要查看记录中对应的验证项和证据。

**新项目脑暴。** 给出目标用户、问题、约束及这次需要做的决定。唯一模式 `research` 会先定义问题，再筛选和深入阅读相关项目的实际文件，比较架构、依赖、维护状态、许可证和可复用设计。验收时看能否据此作出选型，是否说清了 MVP、实现顺序和第一个验证实验。若请求写明“等我确认再开发”，交付停在决策材料。[调研工作流](../workflows/research.md)

**内容创作。** 先选平台，再选交付阶段。平台有 `wechat`、`linkedin`、`dual`，未定时为 `select-channel`。双平台可共用事实底稿，两份成稿分别适配读者。选题、正文、视觉方案、生图、发布、复盘都是可单独请求的阶段。若后来明确要生成两张独立图，分别登记图片 ID、生成、检查独立画布。发布还需对应授权、工具与结果回读。[内容流程](CONTENT.md) · [独立多图验收](qa/content-multi-image.md)

**学术研究。** 用 `research_id` 区分研究。目的不明时用 `select-stage` 盘点。已有明确目的时选 `scope`、`literature`、`math`、`experiment`、`write`、`review` 或 `submission`。例如已要求审查证明但缺少原式，保留 `math`，列出待提供的公式与假设。明确要求全流程时才用 `pipeline`，逐阶段交接。研究项目保存材料清单（Material Passport）、主张证据账本和审查账本。材料改变后，按输入摘要识别过期审查，复核后追加替代记录。投稿检查的最高结果为 `eligible-for-human-review`，由作者完成最终判断。[科研手册](ACADEMIC.md) · [账本模板与检查命令](../templates/academic/README.md)

**交互式伴读。** 用 `reading_id` 区分材料。`read` 保存个人初判、真实问答、主线、分支和检查点。“总结本章，继续伴读”留在 `read`。“把这一节整理成本站草稿”进入 `curate`，沿用相同的阅读 ID 与源 SHA，读取目标站点模型，逐项恢复图表、代码或交互的表达记录。只授权草稿时交付草稿。授权上线时还需读取已发布版本并检查实际页面。“读完再整理”先记下待办意图，达到约定范围后再切换。无法读取远程入口时，可使用用户明确提供的完整独立指令，并在回执中说明来源。[伴读工作流](READING.md) · [独立项目指令](READING_PROJECT_INSTRUCTIONS.md)

除首次使用的公众号练习外，还可以在对应项目试这些请求。

| 项目 | 可以直接发送的请求 | 从结果中核对 |
| --- | --- | --- |
| 新项目脑暴 | “为个人技术博客比较两种开源静态发布方案。我用 Markdown 写作，计划部署到 Cloudflare。给出选型依据、最小范围和第一个验证实验，等我确认再开发。” | 每个方案有可回查的仓库依据，推荐理由能对应使用约束 |
| 学术研究 | “检查这一步推导：从 `a*x = b` 得到 `x = b/a`。列出成立条件、遗漏情形及最小反例。” | 进入 `math`，分别处理 `a ≠ 0` 和 `a = 0`，说明缺失条件如何改变结论 |
| 交互式伴读 | “带我读这份材料，先只读第一节。提出一道思考题，等我作答，再用我的答案讨论。”发送时附上材料。 | 保留第一节检查点，记录用户实际答案。继续同一材料时能从这里恢复 |

## 一次任务怎样加载

`main` 是开发主分支。频道文件里的 `commit_sha` 指向一份固定的 Git 源提交。文件记录中的 `sha256` 用来核对具体内容的字节。一次任务既可以问“用了哪个版本”，也可以问“当时具体读到了哪些文件”。

```mermaid
sequenceDiagram
    participant U as 用户
    participant W as Work
    participant G as GitHub
    participant T as 业务工具
    U->>W: 提出任务或继续操作
    alt 新任务或明确要求升级
        W->>G: 读取 main 上的频道和对应发布记录
        G-->>W: 项目范围、版本和源 SHA
    else 同一任务
        W->>W: 从当前上下文或回执恢复源 SHA
    end
    W->>G: 按源 SHA 读取本次所需的规则和技能
    G-->>W: 返回文件正文
    W->>W: 核对模式、工具、当前授权
    opt 材料和执行条件满足
        W->>T: 执行当前范围内的工作
        T-->>W: 返回可核对的结果
    end
    W-->>U: 交付产物、证据和未完成项
```

| 顺序 | 读取或执行什么 | 可以核对什么 |
| --- | --- | --- |
| 1. 找版本 | 在 `main` 读取 `channels/<channel>.json`，核对同版本的 `releases/<version>.json` | 仓库、版本、完整 40 位源 SHA 和该频道的项目路由一致 |
| 2. 找方法 | 在该源 SHA 读取 `BOOTSTRAP.md`、`project-router.yaml` 和项目路由 | 项目 ID 与路由相符，所选模式在路由中声明 |
| 3. 装入依赖 | 读取公共规则、工作流和所选模式的引用。按 `registry/skills.yaml` 定位技能，按 `registry/skills.lock.json` 核对包文件 | 完整正文来自同一源 SHA。可计算时核对 SHA-256，无法计算时记录未知。`document` 声明技能按文档加载，实际读完后才登记回执 |
| 4. 执行并取证 | Work 检查实际工具与授权，执行当前阶段，读取产物或目标系统结果 | 哪个动作真的发生、哪些条件仍缺，以及结果存在哪里 |

网页、附件、论文、外部仓库和技能收藏都是研究材料。它们的内容不会因为被读取就获得项目规则的权限。各项目的稿件、研究账本、阅读进度放在对应项目或获准的工作区，公开的 Project Router 保存通用方法与脱敏证据。[启动协议](../BOOTSTRAP.md) · [加载与证据协议](PROTOCOL.md)

### 同一个任务会有三种不同的状态

| 观察对象 | 常见状态 | 用上述公众号任务判断 |
| --- | --- | --- |
| 执行包，回答“能开始吗” | `ready`、`needs-input`、`blocked` | 平台和必需能力齐备可为 `ready`。缺必需能力优先为 `blocked`。能力齐备但平台尚未确定则为 `needs-input` |
| 任务回执，回答“交付到哪里了” | `complete`、`partial`、`blocked`、`failed`、`unknown` | 正文和两份方案均通过请求内的验收，可记录完成。第二份方案还缺时记录 `partial` |
| 单项验证，回答“拿到了什么证据” | `passed`、`failed`、`not-run`、`unknown` | 字数可实际计数。未运行的检查记 `not-run`，证据不足记 `unknown`。计划中的图片不能登记为已生成 |

可选能力缺失时，Work 仍可完成不依赖它的部分。例如科研 `math` 可在没有 `code-execution` 时做符号分析，数值复核保留为未运行。伴读 `curate` 可以在无法部署时交付草稿。执行包总是输出 `mutations_authorized: false`，外部写入、发送或部署由宿主按本次有效授权和目标权限判断。

## 验收与恢复

普通任务可以用几行回执。复杂或跨对话任务建议把下面四项随产物保存在业务项目中。新对话恢复时直接提供这份回执。

| 保留什么 | 填写内容 |
| --- | --- |
| 任务身份 | 项目 ID、模式、目标、频道、版本、完整源 SHA。科研补 `research_id`，伴读补 `reading_id` |
| 已读内容 | 实际读取的规则与技能、文件路径、读取方式，以及可核对的摘要。按需追加的技能在实际读取后登记 |
| 结果与验证 | 产物位置、检查动作、观察结果与证据定位。例如实际标题字符数、两份方案各自的图号和画幅 |
| 恢复点 | 已完成项、待办、材料或工具缺口、当前授权止于哪一步。网站交付可记录目标版本与尚待回读的页面 |

公众号练习可以沿用下面的回执格式，把尖括号替换成本次实际观察值。

```text
项目 content-studio / 模式 wechat / 频道 stable
版本 <读取的版本号> / 源 SHA <读取的完整提交号>
已读技能 <实际读完的技能 ID>
交付 <正文位置>、<图一方案位置>、<图二方案位置>
验证 标题 <含标点字符数>，正文 <非空白字符数>，两份方案画幅 <逐份核对结果>
任务状态 <complete 或实际状态> / 恢复点 <下一步或未完成项>
```

**带回旧任务时**，先核对身份与源 SHA，重读必要文件，再从最后一个有证据的步骤继续。即使频道已经更新，旧任务仍使用原 SHA。若无法找回原版本，在回执中说明缺口。用户明确开启新任务或升级后，再解析频道。

例如恢复伴读时，可以发送“继续这份回执中的 `reading_id`，沿用原工作流 SHA。第二节已经读完，第三节尚未开始。这次只做第三节，网站整理留待以后”。同时交给 Work 的回执应含实际 ID、完整 SHA 和上次进度。

**验收机器回执时**，可运行 `python -m router receipt-check <回执文件>`。对于 `complete`，检查器要求存在来源回读和验证记录，且所有列入的验证项均通过。有证据的工具回读、产物检查或人工检查可用于通过项。仓库示例含占位 SHA，适合练习字段。检查器通过仅说明结构及部分一致性合格，真实效果要看产物。设计库回执还需对应的干净快照和 `--artifact-root`。[回执示例](../templates/receipt.example.json) · [设计产物回读](DESIGN_LIBRARY.md)

## 本地复现

这一节面向希望看到实际文件、状态和退出码的读者。以下命令使用 Python 3.11 以上和 POSIX shell。从同一个父目录开始，示例工作树使用尚未占用的目录名。

### 安装并定位发布快照

```sh
git clone https://github.com/hilt21/project-router.git
cd project-router
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
git fetch origin main
```

以下从刚获取的远程主分支读取频道，避免误用本地旧指针。进入固定 SHA 的工作树后，`python -m router` 会运行该快照自带的代码。若在候选代码目录使用 `--root` 指向旧工作树，则运行的是候选编译器，输入来自旧快照。这两种方式分别适合复现发布版和做兼容性对照。

```sh
source_sha=$(git show origin/main:channels/stable.json | python -c 'import json, sys; print(json.load(sys.stdin)["commit_sha"])')
git worktree add --detach ../router-stable-demo "$source_sha"
```

### 对照计划与执行包

```sh
(
  cd ../router-stable-demo || exit 1
  python -m router plan --project content-studio --mode wechat \
    --task '写公众号正文和两张配图方案，先别生图' --capability web-search
  python -m router packet --project content-studio --mode wechat \
    --task '写公众号正文和两张配图方案，先别生图' --capability web-search \
    > ../wechat-packet.md
)
```

`plan` 输出模式、状态、能力、文件路径和摘要，`packet` 还包括选中文件的完整正文。将输出写在工作树外，可保持源提交可辨认。对 stable `v0.1.4` 的实测，`source.kind` 为 `git-commit`，`source.sha` 等于指针里的完整 SHA。该例选中 **7 份文档、2 个技能**，含微信规则，`intended_actions` 为空。

下面摘录该例计划中的实际字段。即使计划就绪，回执仍需另外提供产物和执行证据。

```json
{
  "mode": "wechat",
  "status": "ready",
  "source": {
    "kind": "git-commit",
    "sha": "fc53b5aa22cb89012d712e88118ca963de7d6fe2",
    "base_sha": "fc53b5aa22cb89012d712e88118ca963de7d6fe2"
  },
  "intended_actions": [],
  "mutations_authorized": false,
  "behavioral_verification": "not-run"
}
```

| 在同一条 `plan` 命令上改什么 | 预期结果 | 说明 |
| --- | --- | --- |
| 保留 `--mode wechat` 和 `--capability web-search` | `ready`，退出码 0 | 声明能力满足该模式 |
| 删除 `--mode wechat`，保留检索能力 | `select-channel`、`needs-input`，退出码 2 | 即使任务里有“公众号”，该版 CLI 也由调用方显式选择平台 |
| 保留微信模式，删除检索能力 | `blocked`，退出码 2 | `missing_capabilities` 包含 `web-search` |
| 添加 `--generate-images`，仍只声明检索 | `blocked`，退出码 2 | 缺 `image-generation`。原题只要方案，实际调用应省略此参数 |

这里的 `--capability` 是给编译器的声明。CLI 离线运行。在 Work 里读取 GitHub、核验来源和交付文案仍需实际工具与证据。错误项目或非法模式等配置错误通常返回 1，诊断写入标准错误。

### 区分候选功能与已发布功能

主分支可以在内容路由上显式选择设计方法。以下命令在含有设计库绑定的主分支运行，可从计划中核对选中的单色配图方法。要读取含完整正文的执行包，将 `plan` 换成 `packet`。当前内容项目的 stable `v0.1.4` 尚未注册该适配器。要判断实际可用性，查任务源 SHA 下的技能注册表、绑定和索引。

```sh
python -m router plan --project content-studio --mode wechat \
  --task '做单色配图方案，先别生图' --capability web-search \
  --design-entry visual-plan=mono-color-editorial
```

技能收藏也可以单独检索。下面的命令返回候选材料与采用状态，执行包不会因此装入候选技能。采用一个条目需要审阅固定来源、许可证、依赖与宿主验证，再按需引入活动注册表。[设计库调用与恢复](DESIGN_LIBRARY.md) · [技能地图维护](SKILLS_MAP.md)

```sh
python -m router.catalog find --stage define --query PRD
```

## 从纠错到规则改进

“这一篇换个标题”可以作为当前稿件修改。“以后这个项目的公众号标题含标点最多 20 字，上一次超出了”则提供了明确纠正和长期作用域。先核对现有规则与 Issue，判断问题出在规则缺失还是执行遗漏。

这条标题限制有真实记录。Issue #8 记录了旧版缺少上限的观察，后来发布的微信规则已经包含上限。若本次又给出 21 字标题，先改标题，再核对回执里的源 SHA 和是否实际读过微信规则。关联已有记录时，说明这次复现发现了什么。[原始反馈 Issue #8](https://github.com/hilt21/project-router/issues/8) · [稳定版微信规则](https://github.com/hilt21/project-router/blob/fc53b5aa22cb89012d712e88118ca963de7d6fe2/rules/content-wechat.md)

```mermaid
flowchart TD
    Input["用户纠正或出现可复核的偏差"] --> Triage{"需要持续跟踪吗"}
    Triage -->|仅修改当前产物| Edit["修订本次交付"]
    Triage -->|有长期约束或可复用证据| Read["按当前 SHA 读反馈技能并查重"]
    Read -->|已有同类 Issue| Link["关联已有 Issue"]
    Read -->|尚无同类 Issue| Auth{"已授权公开写入吗"}
    Auth -->|无授权| Draft["留在对话中的脱敏草稿"]
    Auth -->|已授权且工具可用| File["创建 Issue 并回读 URL"]
```

1. 记录项目、平台或阶段、源 SHA、观察、预期、可复现输入和脱敏证据。根因未知时如实登记。检索已有 Issue 时比较问题机制与适用范围，避免只按标题判断重复。
2. 在回执中区分 `drafted`（草稿）、`linked-existing`（已关联）、`filed`（已创建并回读）和 `blocked`（依赖条件缺失）。无法查重时说明缺口，保留草稿。ChatGPT Memory 的提示与 GitHub 写入分别取证。
3. 维护者用相同输入比较旧版和候选版，增加一个容易误触发的反例，说明影响范围和回滚方式。Issue、PR 合并和频道发布分别产生不同的记录。

这里描述的是含每轮反馈检查点的版本，例如本手册核对的 stable。科研 preview `v0.2.0-rc.2` 的启动协议只要求遇到实质偏差或纠正时采集，使用时以固定源码为准。本地 `feedback-draft` 可根据有效回执产生 Issue 正文，提交和回读发生在获授权的宿主中。[反馈流程与去重](../feedback/README.md) · [科研预览版启动协议](https://github.com/hilt21/project-router/blob/5010dce4d4b2edc1b18398a5f868cb8cf5a10cfc/BOOTSTRAP.md)

可在仓库根目录用模板练习“检查回执，再草拟反馈”。下例使用虚构的演练观察和模板中的示例 SHA。真实反馈应改用本次任务的回执与证据。

```sh
python -m router receipt-check templates/receipt.example.json
python -m router feedback-draft --receipt templates/receipt.example.json \
  --category quality --scope project \
  --observation '演练用的候选项目对比表缺少许可证来源' \
  --expected '每个候选项目给出已读取的许可证文件或明确记录缺口'
```

第一条命令可返回 `authenticity: not-verified`，第二条将 Markdown 正文打印到终端。真正提交后才会出现可回读的 Issue URL。

## 维护与验证

| 改动意图 | 从哪里改 | 先看什么结果 |
| --- | --- | --- |
| 调整一个平台的内容要求 | 对应的 `rules/content-*.md`。阶段交接改 `workflows/content.md` | 仅请求正文时交付止于正文。单平台执行包只选中自己的平台规则 |
| 修改某个模式加载的文件或能力 | `routes/<project>.md` 中的公共依赖及 `mode_config` | 默认模式、显式模式、缺必需或可选能力分别跑一次 `plan` |
| 引入或修改活动技能 | `skills/<id>/`、`registry/skills.yaml` 和需要它的路由或工作流 | 有意修改后运行 `python -m router lock --write`，审阅新增、删除和摘要变化，再运行 `lock --check` |
| 增加一个项目入口 | 在 `project-router.yaml` 登记 ID 和路由，增加工作流、项目规则和评测 | 先验证候选源，再让目标频道包含该项目。纳入 `bootstrap/` 的短入口必须能解析到实际发布记录和对应路由 |
| 更新技能收藏或设计库快照 | 收藏从 `catalog/skills/` 的数据源维护。设计方法走绑定和固定来源的同步流程 | 收藏运行 `router.catalog render` 和 `check`。设计库检查所选文件、摘要、组合与完整执行包预算 |
| 修改 Python 行为 | 从负责该职责的模块进入，表内给出对应测试 | 比较相同输入的计划、执行包和退出码，检查旧 `router.core` 调用入口。[模块与测试分工](ARCHITECTURE.md) |

并行开发时，各任务在独立 worktree 内维护自己的项目文件和测试。若两个任务同时引入技能，先约定技能 ID、依赖及模式输出，再由一个任务整合共享注册表和锁文件。行为兼容的重构可用 `python evals/compare_compiler.py <基线工作树>` 逐字节比较两个 CLI。

**提交候选 PR 前**，从候选仓库根目录运行以下检查。先写清希望改变的行为和应当保留的反例，便于判断回归失败的意义。

```sh
python -m router lock --check
python -m router validate
python -m router.catalog check
python -m router eval
python -m unittest discover -s tests -v
```

`validate` 遍历各项目模式，检查依赖图、字节预算、频道、入口和文档链接。`eval` 回放确定性的路由用例。CI 还检查历史发布记录、已保存的探针产物、内容回放和合成科研生命周期。若修改的是 Work 如何判断自然语言、调用工具或恢复上下文，另做对应真实 Work 场景，记录源 SHA、输入、观察和未测项。[CI 步骤](../.github/workflows/validate.yml) · [评测分层](../evals/README.md) · [真实 Work 验收](WORK_ACCEPTANCE.md)

## 发布与回滚

功能 PR 合并后，`main` 有了新的候选源提交。入口用户何时收到它，取决于目标频道何时指向这份源。发布分两次提交。先合并源码得到 SHA，再提交引用该 SHA 的发布记录和频道指针。

```mermaid
flowchart TD
    Source["源码提交 S 已合并"] --> CI{"S 的验证和 CI 通过吗"}
    CI -->|失败| Fix["修正候选源并重新验证"]
    Fix --> Source
    CI -->|通过且获准发布| Record["创建版本记录，指向 S"]
    Record --> Channel["提交并合并目标频道更新"]
    Channel --> New["新任务读取 S"]
    Channel -->|需要回滚| Old["用新提交将频道指向旧记录"]
    Old --> RevertRun["后续新任务读取旧 SHA"]
```

| 步骤 | 维护者操作 | 完成证据 |
| --- | --- | --- |
| 1. 确定发布对象 | 确认目标频道、允许分发的项目、全新版本号和通过 CI 的完整源 SHA，同步对应干净工作树 | 源提交可从远端读取，CI 对应相同 SHA |
| 2. 创建发布记录 | `release-create` 在本地核对受管文件与源提交，生成 `releases/<version>.json` | 审阅版本、SHA、验证范围、路由。命令默认填入源中的全部路由。限定项目的发布须在首次提交记录前核对准确子集及现有入口 |
| 3. 切换目标频道 | `promote` 将选定记录写入 `channels/<channel>.json`。验证后按授权提交、合并分发文件 | 从 GitHub 的 `main` 回读频道和发布记录，核对两者相同，并按源 SHA 回读项目路由 |
| 4. 回滚 | 选择已验证旧记录，对同一频道再次执行 `promote`，经验证后提交频道变更 | 后续新任务解析到旧 SHA。运行中的任务继续使用自己的 SHA，历史发布记录可追溯 |

**本地演练。** 下面只在新建工作树中写入演练记录与 `playbook-demo` 频道。使用一个尚未占用的目录，所有演练结果都留在本地。实际发布时使用获准的版本与频道，并完成上表的远程回读。

```sh
git worktree add --detach ../router-release-demo origin/main
(
  set -e
  cd ../router-release-demo
  old_version=$(python -m router channel stable | python -c 'import json, sys; print(json.load(sys.stdin)["version"])')
  source_sha=$(git rev-parse HEAD)
  python -m router promote --version "$old_version" --channel playbook-demo
  python -m router release-create --version v0.0.0-playbook.1 --commit "$source_sha"
  python -m router promote --version v0.0.0-playbook.1 --channel playbook-demo
  python -m router channel playbook-demo
  python -m router promote --version "$old_version" --channel playbook-demo
  python -m router channel playbook-demo
)
```

第一次查询演练频道应返回 `v0.0.0-playbook.1` 和 `source_sha`。最后一次应返回原来的稳定版本及其旧 SHA。发布流程和新频道的首次建立另有专门说明。[发布与回滚规程](RELEASING.md)

## 故障速查

| 现象 | 先检查什么 | 恢复方式 |
| --- | --- | --- |
| Work 说读不到入口、频道或路由 | 核对 repository、path、ref，确认目标频道的发布记录确实包含项目，连接返回完整正文 | 恢复所需读取能力或纠正入口，重新读取。保持项目指定频道，先交付可独立进行的部分 |
| 在 `main` 看得到新规则，Work 行为仍旧 | 比较任务回执的 SHA、当时频道的 SHA 和功能提交 | 旧任务从原快照恢复。新任务若也读到旧版，查看该功能是否已发布到本项目的频道 |
| 计划返回 `needs-input` 或 `blocked` | 看 `mode`、`missing_capabilities`，把必需能力与 `missing_optional_capabilities` 分开 | 明确模式或补齐实际所需工具。只缺可选工具时继续可独立执行的部分 |
| 出现 `Skill lock mismatch` 或执行包超预算 | 查实际技能文件差异、引用范围及完整包大小 | 意外漂移先恢复。有意改动审阅后重算锁。超预算可拆阶段或减少当前不需要的资源 |
| 本地 `source.kind` 为 `working-tree`，或恢复时 SHA 不明 | 运行 `git status --short`，检查是否在目标提交、是否把输出写进了源码树 | 在独立干净工作树复现。历史任务缺 SHA 时保留未知，找回回执后再恢复 |
| 回执称已发布，但拿不出可核对结果 | 检查授权目标、写入响应、发布版本与页面回读 | 记录实际完成的最远一步，补齐证据后更新状态 |
| 研究材料更新后仍显示旧审查 | 核对材料摘要和原审查的输入绑定 | 复核后追加替代记录，保留旧审查和当时引用的版本 |
| 伴读整理时遗漏图表或交互 | 对照原章节登记的 Expression Records，检查原位置、图号及交互的预期结果 | 逐项恢复并验证。有标题但缺内容的图列入缺失清单 |
