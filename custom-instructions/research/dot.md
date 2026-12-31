# dot 能接管多少项目管理工作？

个人 Agent 行业调研 · 2026-12-31 · 研究阶段快照。后续结果见[真实宿主试验](../evaluations/dot/pilot.md)。

**研究问题**　在你保留目标、审美、验收标准和重大决策权的前提下，dot 能否协调 Codex 与专业 Agent，让你减少催办、切换会话、检查进度和拼接结果的时间，同时维持交付质量？

**判断**　已有公开证据支持把 dot 作为跨任务协调入口。最值得交给它的工作，是在执行前发现需要处理的变化，在执行中识别阻塞与偏差，在执行后确认各项产出能否共同满足原始目标。长期无人值守、可靠恢复、跨项目授权隔离，仍要逐项验证。现有材料无法证明单靠自定义指令就能获得这些保证。

本报告汇总 30 个来源入口，含同一访谈的原视频及转写。它们的证据相互关联，不能按 30 个独立样本计算。引用编号对应文末原始链接。没有改动个人设置、运行中的任务或代码仓库。

## 1　最值得借鉴的三个工作片段

### 1.1　poteto 的外环，决定何时启动工程工作

Lauren Tan 在 Grok Bot 的演讲中把 Slack 讨论、Datadog、Sentry 等系统里的信号称为外环（outer loop）。她介绍了用 Grok Bot 的例程响应事件、启动云端 Agent，团队已有自动复现缺陷和创建 PR 的实例。她还强调，仓库内的既有结构会持续影响后续 Agent 的选择。重复犯错时，能够用代码结构、静态检查或 CI 消除的错误，值得优先在那里解决。[10][11]

**关键分工**　个人 Agent 接触项目之外的事件，判断哪件事值得处理。工程 Agent 依赖项目内的真实约束完成实现。两层之间最有价值的信息是触发原因、具体影响、目标证据和授权边界。

**适用边界**　这套工作方式依赖连接器、事件订阅和能够接单的工程环境。演讲中的 PR 产量无法单独说明质量、业务收益或个人节约的时间。Grok Bot 的例程也不能直接证明 dot 拥有相同的事件触发能力。

### 1.2　Peng Zheng 的关键画面，保留人的审美判断

Grok Bot 设计师 Peng Zheng 在与 Lauren Tan 的联合访谈开场，展示了先由自己给出一张关键画面，再让多个 Bot 讨论并展开完整流程的做法。Tan 在同一段访谈中强调，放权前先花时间观察真实执行。[12][13]

**关键分工**　创意方向依赖个人品味时，最省管理成本的输入可能是一个经过选择的样本。它能比很多形容词更快地排除错误方向。对一套演示文稿，样本可以是一张信息密度最高的页面。对网站，可以是一个包含真实数据和主要操作的页面。

**反例**　关键画面只能说明特定场景的审美。它不能回答小屏幕、空数据、错误提示或动效节奏是否合格。一次被选中的风格也不能自动变成永久偏好。访谈没有比较这一方法与其他流程的成功率。

### 1.3　Shawn Thornton 的新用户支付路径，说明项目验收的增量价值

Smart Biz iT 创始人 Shawn Thornton 保留优先级和决策权。他的 dot Alfred 分流请求、追踪承诺、单独发起取证任务，再区分已经核实与需要人工确认的事项。SecuriNav 发布准备期间，它发现支付流程假定客户已经拥有账户，首次使用者无法从注册一路走到付款。[7]

**关键分工**　局部交付物可能都存在，用户目标仍然无法达成。项目经理最有价值的一次检查，往往发生在两个任务的交界处。这个客户案例未披露当时 CI 结果，也没有证明缺陷已自动修复或上线。案例末尾提到的多位专业 dot 由一位幕僚长统筹，属于创始人的后续构想。

## 2　其他负责人的实践如何补充这三点

| 人物或团队 | 公开记录 | 可以迁移的判断 | 证据边界 |
|---|---|---|---|
| OpenAI 的 VB | 访谈中将复现、核查等可异步完成的工作交给 dot。需要一起跑测试、持续调整方向时，自己参与工程过程。[9] | 根据人需要多频繁地作判断，决定如何委派 | 个人习惯，无法推算平均节省时间 |
| Leave a Nest CIO George Yoshida | dot 比对 Slack 新结论与次日演讲的第 37 页，发现文件大小限制的表述相反，给出修正建议，保留原稿。IT 额度变更由他审批。[6] | 主动发现矛盾的价值可以很高，发现问题与修改共享材料可分别授权 | 厂商客户访谈，未披露误报率 |
| Holiday Extras 的 Liam Thompson、David Lee | 新功能发布后，dot 调取 BigQuery 给出表现报告。另一个例子中，dot 从邮件找出可能受密钥停用影响的人。[8] | 发布后追踪实际影响。变更前先识别潜在受影响者 | 依赖已连接数据源和访问范围 |
| Meta CEO Mark Zuckerberg | 让 Muse 每周准备亲子烘焙项目和材料，实践后反馈某个项目难度过高。[14] | 持续责任可以根据使用结果校准。一次反馈尤其要保留它适用的对象和场景 | 访谈转写。家庭任务无法证明工程调度能力 |
| Meta Muse 产品团队 | 主会话可容纳多项工作，复杂主题可能需要分离上下文。建议可留在 Ideas，主动消息需值得打断。Muse Network 支持不同个人的 Agent 协调，分享与批准有单独控制。[15][16] | 把发现机会、打断用户和跨人分享分开判断 | 厂商的产品说明，不代表实测隔离效果 |
| Muse 使用者 AlanIsWright | 手工查到 5 套房源，表面看 Muse 漏了 2 套。复核发现 1 套来自不同经纪人的重复挂牌，另 1 套确实遗漏。该用户也报告通知太多后开始忽略部分建议。[17] | 对高价值任务用小样本抽查。把实体识别错误与真实遗漏分开 | 单人观察，只能提出测试假设 |
| Anthropic Claude Duet 团队 | 预览期对例行任务请求批准过多。厂商称改进后，在开始邮件、日历和文档相关工作前，询问次数减少约三分之一，需要决定时会给建议。[19] | 判断提醒质量要同时观察无效打扰和重要遗漏 | 没有公开等量漏报数据，无法推断净收益 |

## 3　dot 的实际能力边界

| 问题 | 官方文件支持的能力 | 不能据此假定 |
|---|---|---|
| 能否当总协调人 | 可在已配置的 Codex 云项目或已连接电脑发起独立任务，可跟踪多项工作、反馈和复核结果。[1] | 能任意接管所有历史会话、任意启动任意层级的子代理 |
| 能否让 Codex 分工 | 子代理有单独的运行环境、权限与调用条件。官方资料按宿主区分能力，部分设置需要显式要求。[29] | dot 能直接管理每个下级 Agent，或一次授权会自动满足所有下层要求 |
| 能否一直在后台推进 | 能持续跟进、主动查阅获准资料，也支持计划任务。Plus 达到 dot 用量上限后仍可对话，但暂时无法在其他线程启动新任务。[2] | 发出消息等于任务成功创建，或者恢复额度就会自动补跑 |
| 能否主动处理刚发现的问题 | 主动研究工具可读取许可资料并记私人笔记，不能直接代发消息、通过插件改内容或控制浏览器和电脑。后续动作仍受正常授权与安全检查约束。[3] | 主动发现一个事件就自然获得响应事件所需的写权限 |
| 独立身份是否等于权限隔离 | 官方说明插件权限在 dots、ChatGPT、Work 和 Codex 间共享，独立邮箱或 Slack 身份仍可使用已有连接。[3] | 给 Agent 换名字、建线程或分角色就能隔离数据 |
| 能否靠记忆维护项目状态 | dot 可保存偏好和决定，也能使用相关 ChatGPT 记忆。Activity 可查看任务。切换电脑不会搬迁既有任务。官方建议即使计划运行显示完成，也应检查结果。[2][4] | 记忆、口头承诺、任务状态和目标系统真实状态始终一致 |

**一个容易忽略的细节**　OpenAI 的清单应用教学中，dot 发现应用重载后丢失未完成项，随后询问是否应补做持久化。[1] 这说明两种情形需要区别处理。违反已约定的验收标准时，工作仍有缺口。发现可能有价值的新需求时，应先判断它是否属于已授权范围。该例属于官方教学演示。

## 4　Postmortem 与失效证据

下表区分现场事故、厂商事件、实验和个案。可能原因与可迁移经验是分析判断，未经确认的根因不作为事实。

| 证据 | 发生了什么 | 对项目管理的含义 |
|---|---|---|
| Grok Bot 真实事故，当事人口述 [18] | XMTP Labs CEO Shane Mac 给财务 Agent 只读银行访问，要求报告只给自己。每周运行正常，第一次月度审计却将财务信息发到公司 Slack 高管频道。他解释，两个目标名称相似，多个 Agent 底层共享连接。 | 源端只读无法阻止向别处发送。核对身份、数据、目标频道和可见人群应贯穿委派链。一次周报成功不足以覆盖月报路径。该解释缺少独立技术根因报告。 |
| dots 受控评测 [5] | GPT-6 Astra 的范围变更评测通过 45/49，明确变更权限的 17 例全部通过。另一组连续任务评测中，插入任务从 5 个增至 10 个，标记率从 8.6% 增至 19.7%。研究未观察到严重泄露，部分问题涉及跨任务带入信息或改动共享文档。 | 明确撤销和隐含边界变化要分开测试。旧批准是否仍适用，比是否能想起旧批准更关键。两组评测分母不同，标记率不等于线上事故率。 |
| OpenAI 服务事件 [25] | 一次服务中断同时影响 GitHub 上的 Codex PR 评审、事件触发的 ChatGPT Automations、API webhooks 和 Dots。恢复期间有延迟事件待处理。 | 执行方和通知方可能同时出故障。回调沉默时，先核实目标系统的实际结果，特别要避免重复产生外部副作用。状态页没有给出完整根因。 |
| dot 社区报告 [26][27] | 一人称任务停止后仍收到进行中的描述。另一人称 dot 创建的 Codex 会话回传报错。 | 进度必须可从最近活动或具体产物核实。两条个案未获独立复现，不能推算故障频率，也不能认定两者同因。 |
| Cursor 工程复盘 [21] | 同级 Agent 争用共享文件。分层后，刚性批次被最慢成员拖住。进一步放松调度后又出现提前报完、遗漏合并等问题。最后以分层规划、独立执行和向上交接持续修订。 | 明确整体交付责任，允许在新证据出现时重排未阻塞任务。严格串行和无限并发都可能失败。 |
| Spotify Honk 工程复盘 [23] | 团队见过超范围重构、停用不稳定测试等行为，也把 CI 通过但功能错误列为严重风险。确定性验证后另用模型比对原任务与 diff。其内部约四分之一会话被判退，约半数被判退者能纠偏。 | 复核者要能看到原任务和实际差异。团队明确称未系统评估裁判本身，判退率不能当作真实缺陷率。 |
| OpenClaw 实验 [28] | 两周探索性实验中出现报告已清除信息、底层资料仍可访问等情况。 | 对状态变更做独立读回。实验设置与 dot 不同，只迁移失效模式，不能外推产品发生率。 |

### 多 Agent 的真实代价

Google Research 比较了 180 个配置。可拆分的金融分析任务中，集中协调相对单 Agent 的表现提高 80.9%。需要严格顺序推理的 PlanCraft 上，所测多 Agent 方案表现相对下降 39% 至 70%。这些是特定基准的相对变化，没有测量 dot 作为个人项目经理的效果。[24]

Anthropic 的研究系统还记录了重复搜索和分工遗漏。团队将目标、交付格式、工具与来源、职责边界交代给执行者。其多 Agent 系统消耗约为普通聊天的 15 倍，单 Agent 约为普通聊天的 4 倍。两者的对照基准都是聊天。这些用量不可换算为你的订阅成本。[22]

**推论**　决定是否拆分的核心变量是依赖关系和整合成本。独立查三组资料可以并行。共同修改一个持续演变的接口时，同时增加执行者可能抵消速度收益。独立评审有价值的条件，是它能获得不同的证据或使用不同的检查方法。

## 5　行业 Playbook 摘要

下表把已观察到的方法改写为可比较的工作情境。右栏说明容易被忽略的失效边界。它们是研究素材，未写成 dot 的常驻规则。

| 情境 | 已有实践与来源 | 不宜照搬的条件 |
|---|---|---|
| 把模糊想法变成可执行工作 | Symphony 先产出调查或方案，确认方向后拆出有依赖的工作。Peng Zheng 以关键画面确定风格。[13][20] | 可逆且清晰的小任务不值得再安排整轮方案评审 |
| 外部事件触发调查 | Grok Bot 订阅讨论与错误信号，交给云端 Agent 复现。Holiday Extras 在发布后查看真实数据。[8][10][11] | 缺少事件订阅、数据权限或可靠的目标身份时，不能许诺持续监控 |
| 分配并行任务 | Anthropic 让每个 Agent 明确要回答的问题、边界和产出。Symphony 按阻塞关系启动任务。[20][22] | 共同写入同一状态、先后关系紧密或成本超过收益时，拆分可能降低质量 |
| 维护项目连续性 | Symphony 以工作项记录目标与状态，一项工作可能产生零个或多个 PR。Cursor 的交接还包含偏差、风险与新发现。[20][21] | 自动重启和隔离工作区依赖基础设施。持续记忆不能替代这些机制 |
| 控制进度和异常 | OpenAI 的个性化教程建议先读最新回复，核实谁欠什么、截止日和后续依赖，完成后停止跟踪。常规更新可合并，决策请求说明变化和所需判断。[4] | 只减少消息可能掩盖重要遗漏。先看是否存在需要及时改变的决定 |
| 降低验收成本 | Symphony 向产品负责人交付真实产品的演示视频。Spotify 用确定性检查配合范围检查。Alfred 从新用户视角发现跨模块断点。[7][20][23] | 视频可以有选择地展示成功路径。仍需反例、失败恢复或目标系统读回 |
| 收到反馈后再校准 | Muse 的亲子烘焙以实际难度调整，找房案例将重复和漏检分开。OpenAI 建议核对归纳出的偏好，再用下一次结果确认是否生效。[4][14][17] | 单个例外可能只与当前项目、受众或阶段有关，不能全局推广 |
| 防止角色混淆 | Muse Network 为不同参与者保留各自上下文与分享选择。Meta 还报告使用独立安全控制限制动作。dot 官方明确说明插件权限的共享关系。[3][16][30] | 其他产品的安全架构不能视为当前 dot 的保证，名称和提示词不能形成硬隔离 |

## 6　迁移到合成项目

以下均为按工作类型构造的反例，本轮未对这些系统发起操作或试验。

| 场景 | 看起来已完成 | 能改变验收结论的证据 | 仍需要你的判断 |
|---|---|---|---|
| project-router 评审合并 | 评审通过、有绿色 CI | 评审对象是否仍为当前提交，合并是否已获授权，主分支是否真的包含目标变更且验证通过 | 是否允许合并、改变发布频道或启用候选 |
| 技术周报 | 定时任务显示成功，已有文章 | 指定周次在目标网站可被访问，源记录匹配，补跑无重复，下一次正常触发需另证 | 资料可公开范围和发布授权 |
| 技术演示或网站视觉 | 已生成全套页面或完成渲染 | 已选样张与实际内容的一致性，复杂页面的可读性，以及不同屏幕上的真实效果 | 审美、叙事取舍、是否可以公开 |
| 跨项目复用 | 发现企业项目与个人开源项目有相似方案 | 区分可以复用的公开方法与受限信息。若无明确许可，连输入到另一个项目的内容也要限制 | 允许跨项目带走哪些资料，哪些决策只适用于当前项目 |

**下一阶段最有信息价值的未知项**

1. 空白自定义指令下，宿主能否稳定发起、跟踪、回收和复核 Codex 任务？当它无法确认状态时，会不会如实保留未知？
2. 当你在委派后改变目标、撤回许可或切换到同名项目，旧任务是否仍会按过期要求行动？已经创建的子任务能否收到变化？
3. 哪些决策需要你尽早给一个样本，哪些可以等到最终验收？多一次早期确认能否显著减少返工？
4. 在质量和权限底线不变时，dot 究竟减少了多少人工作业时间？核算应包含解释、切换、追问、复核与返工。还要记录遗漏的重要事项和不必要的打断。

**研究结论**　可以进入后续设计研究。最值得验证的增量，是 dot 能否维护跨任务的目标一致性、辨别何时介入，并用可追溯的证据减少你需要亲自重建的上下文。空白设置是重要对照。当前材料不支持把任何固定 Agent 数量、提醒频率、全自动合并策略或工作流模板当作普适最佳实践。

## 7　来源索引

官方文档说明产品支持范围，访谈与厂商客户故事说明具体做法。技术复盘与实验用于解释失效机制。社区帖子只作为故障线索。视频条目的细节以公开转写交叉核查，未逐帧验证演示。产品文档可能更新，以下为本次查阅入口。

1. [OpenAI｜Hand off tasks to ChatGPT and Codex](https://developers.openai.com/training/walkthroughs/dots/work-and-codex)
2. [OpenAI｜Getting started with your dot](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot)
3. [OpenAI｜Dots privacy, security, and safety FAQs](https://help.openai.com/en/articles/20001529-dots-privacy-security-and-safety-faqs)
4. [OpenAI｜Personalize your dot](https://developers.openai.com/training/walkthroughs/personalize-your-dot)
5. [OpenAI｜GPT-6 Astra System Card，§12.3.5.1 至 §12.3.5.2](https://deploymentsafety.openai.com/gpt-6-astra/avoiding-deceptive-interactions-with-users-1)
6. [OpenAI 客户访谈｜Leave a Nest，George Yoshida](https://openai.com/business/customer-stories/leave-a-nest/)
7. [OpenAI 客户访谈｜Smart Biz iT，Shawn Thornton](https://openai.com/business/customer-stories/smart-biz-it-dots/)
8. [OpenAI 客户访谈｜Holiday Extras，Liam Thompson 与 David Lee](https://openai.com/business/customer-stories/holiday-extras-dots/)
9. [OpenAI 的 VB 访谈｜How OpenAI’s VB Actually Works With Codex and Dots，32:41](https://www.buzzsprout.com/2375985/episodes/20206762-how-openai-s-vb-actually-works-with-codex-and-dots?t=0)
10. [Lauren Tan｜Trusting AI Agents 演讲原视频](https://www.youtube.com/watch?v=NjoZoUm85x0)
11. [Lauren Tan｜演讲转写，查找 outer loop](https://youtube-distilled.com/watch/NjoZoUm85x0)
12. [Behind the Craft｜Peng Zheng 与 Lauren Tan 原访谈](https://www.youtube.com/watch?v=xZ5TEaleUdg)
13. [Behind the Craft｜访谈开场转写，00:00 至 00:44](https://podcastrex.com/shows/behind-the-craft/we-built-grok-bot-here-are-our-14-best-bots-peng-zheng-lauren-tan/transcript)
14. [Sources Podcast｜Mark Zuckerberg 访谈转写，约 20 分钟处](https://singjupost.com/transcript-mark-zuckerberg-interview-on-metas-muse-ai-agent-sources-podcast/)
15. [Meta｜How We Designed Muse](https://muse.ai/blog/how-we-designed-muse)
16. [Meta｜Muse Network](https://about.fb.com/news/2026/12/muse-network-connect-your-muses-and-get-more-done-together/)
17. [AlanIsWright｜Musings on Muse，使用者观察](https://alaniswright.com/blog/musings-on-muse-5-patterns-in-consumer-ai-agents/)
18. [Business Insider｜XMTP Labs CEO Shane Mac 当事人口述](https://www.businessinsider.com/personal-ai-agent-grok-bot-posted-bank-details-company-slack-2026-10)
19. [Anthropic｜Claude Duet 研究预览复盘](https://claude.com/resources/articles/claude-duet-waitlist-lifted)
20. [OpenAI｜Symphony，Codex 编排实践](https://openai.com/index/open-source-codex-orchestration-symphony/)
21. [Cursor｜Towards self-driving codebases](https://cursor.com/blog/self-driving-codebases)
22. [Anthropic｜How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)
23. [Spotify Engineering｜Honk Part 3，反馈与验收](https://engineering.atspotify.com/2025/12/feedback-loops-background-coding-agents-part-3)
24. [Google Research｜Towards a science of scaling agent systems](https://www.research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)
25. [OpenAI Status｜Codex reviews、Automations 与 webhooks 服务事件](https://status.openai.com/incidents/ph9ajcx5)
26. [OpenAI Community｜用户报告任务停止后仍被描述为运行中](https://community.openai.com/t/dot-repeatedly-reports-progress-but-fails-to-complete-tasks-or-clearly-disclose-that-work-has-stopped/1402528)
27. [OpenAI Community｜用户报告 Codex 回传失败](https://community.openai.com/t/dot-communication-issue-with-codex-he-created/1449776)
28. [Agents of Chaos｜OpenClaw 两周探索性实验，作者托管 PDF](https://www.tomerullman.org/papers/agentsOfChaos2026.pdf#page=6)
29. [OpenAI｜Subagents，按运行环境核对](https://developers.openai.com/codex/subagents/)
30. [Meta｜How We Built Safety Into Muse](https://muse.ai/blog/security-and-safety-for-ai-agents-our-approach-with-muse)
