# 架构与边界

| 层 | 来源 | 职责 |
| --- | --- | --- |
| 项目入口 | bootstrap 下的短指令 | 固定项目 ID、可信来源和失败策略 |
| 分发入口 | `main` 的 `channels/<channel>.json` | 按项目入口指定的频道解析版本和不可变源 SHA |
| 指令快照 | 源 SHA 下的 routes、rules、workflows、skills | 按需加载方法和约束 |
| 环境 | Work 当前可用的插件和工具 | 提供读取、检索、生图等实际能力 |
| 验证 | CLI、工具回读和产物检查 | 分开记录静态、行为及真实平台证据 |
| 迭代 | Issues、PR、release records | 从证据提出修改并支持回滚 |

## 按改动定位代码与测试

| 要改什么 | 实现入口 | 最小验证 |
| --- | --- | --- |
| 文件读取、路径检查、技能注册与锁 | [repository.py](../router/repository.py)、[skills.py](../router/skills.py) | `python -m unittest tests.test_router` |
| 模式、依赖顺序、能力声明与执行包 | [routing.py](../router/routing.py)、[compiler.py](../router/compiler.py) | `python -m unittest tests.test_modes tests.test_router` |
| 设计库清单、阶段组合、可选资源 | [design.py](../router/design.py) | `python -m unittest tests.test_design_library` |
| 项目入口、频道读取、版本发布 | [channels.py](../router/channels.py)、[releases.py](../router/releases.py) | `python -m unittest tests.test_bootstraps tests.test_releases` |
| 交付回执与反馈草稿 | [receipts.py](../router/receipts.py) | `python -m unittest tests.test_receipts tests.test_design_library` |
| 科研材料、审计有效性、投稿门槛 | [academic.py](../router/academic.py) | `python -m unittest tests.test_academic_records` |
| 技能目录的导入、检索与生成 | [catalog.py](../router/catalog.py) | `python -m unittest tests.test_catalog` |
| 按当前计划列出与摘读技能 | [disclosure.py](../router/disclosure.py)、[cli.py](../router/cli.py) | `python -m unittest tests.test_disclosure` |
| 全库静态检查与路由评测 | [validation.py](../router/validation.py) | `python -m unittest tests.test_evaluation` |
| 命令参数、输出与退出码 | [cli.py](../router/cli.py) | `python -m router --help`，并运行相应领域测试 |

`router.core` 保留已有 Python 调用入口。新实现直接导入负责该行为的模块。下图展示发布校验到编译器的主要依赖，箭头从调用方指向被调用方。

```mermaid
flowchart TD
    Release["releases"] --> Validate["validation"]
    Release --> Channel["channels"]
    Validate --> Channel
    Validate --> Compile["compiler"]
    Compile --> Route["routing"]
    Compile --> Design["design"]
    Design --> Route
```

一次 `plan` 或 `packet` 调用读取配置并校验技能锁，再选择模式、收集依赖和设计材料。编译器用收集到的同一份文本计算文档摘要、拼装执行包并检查完整字节预算。下一次命令重新读取工作树。全库静态检查在同一次运行内复用已验证的输入。

### 多个 Agent 同时开发

1. 按表中职责拆分任务。各自在独立 worktree 中修改负责的模块、业务文件和对应测试。改动单个项目的工作流时，从该项目的 `routes/`、`rules/`、`workflows/` 及对应路由用例入手。
2. 会影响其他任务的接口提前写清楚。例如调整路由输出时，先约定文档顺序、必需能力和缺失能力的表示。新增技能涉及共享注册表和锁文件，由一个任务整合相关变更，再执行 `lock --check`。
3. 合并前运行领域测试和 [全库检查](../AGENTS.md)。[架构测试](../tests/test_architecture.py) 检查 Python 静态导入环、内部模块对兼容入口的依赖，以及编译器是否依赖发布、回执或目录模块。

对需要保持行为兼容的重构，在候选分支创建一个基线 worktree，运行以下对照。两个版本的 CLI 读取同一份基线输入，Git 源标识也相同。脚本对每次调用比较标准输出、标准错误和退出码，覆盖路由评测、声明模式和已配置的设计组合。要同时验证旧配置，可用 `--inputs` 指向对应频道源 SHA 的 worktree。

```sh
git worktree add --detach ../router-before origin/main
python evals/compare_compiler.py ../router-before
```

## 指令、分发与宿主边界

配置图包含 route 的公共 rules、workflow、skills、文档 includes，以及 schema 2 当前模式的依赖。CLI 校验每种模式，执行包仅载入选定模式；完整包大小含元数据和文件标识。图外的研究材料不进入规则图。

`catalog/skills/` 保存收藏元数据、候选条目和来源审阅记录。`python -m router.catalog` 提供离线导入、检索、生成和校验；独立采集脚本显式联网读取公开收藏。编译器拒绝 `catalog/` 路径进入指令图。目录更新不安装技能、不更改路由或频道，也不代表真实宿主验证。详见 [Skills Map](SKILLS_MAP.md)。

活动 skills 注册为 `document`，其中七个服务科研阶段。读取 SKILL.md 不等于原生 skill 调用。外部成熟 skill 在验证许可证、来源 SHA、工具和宿主兼容性后，才可经 PR 引入。当前没有传递依赖安装器和模型 API。

设计库以不可变快照和活动指针同步到本仓库。项目与阶段绑定由 registry/design-library.json 配置，编译器只装入选中文档，并验证单阶段与已声明组合的完整包预算。来源、文件和产物摘要进入可核对回执，详情见 [设计方法包](DESIGN_LIBRARY.md)。

同一任务固定源 SHA。仓库 main 上的交付文档和稳定指针可以晚于源提交；执行时以指针里的源提交为准。发布记录不可改写，回滚通过切换指针产生新的 Git 提交。

bootstrap 下的入口使用 schema 1 元数据声明 project_id、repository、channel。validate 核对元数据与正文、频道文件、不可变发布记录及该频道的项目路由，防止入口引用未发布频道。此检查离线运行，不证明远程 Git 对象存在或 Work 已安装入口。只有实际发布的入口放在 bootstrap，草稿放在其他文档目录。

`plan` 和 `packet` 不发起网络请求。项目 ID、声明能力和可选显式模式由调用方提供。CLI 无法证明模型是否完整执行了 skill，也无法约束模型或宿主工具的权限。

云端 Work 的插件 hooks 不能作为可靠的任务结束事件。`BOOTSTRAP.md` 与公共规则增加每轮反馈意图检查点，以提高明确纠错被处理的概率；这是宿主执行的语义检查，仍存在遗漏可能，不构成确定性自动捕获。未来若需要强保证，应由宿主适配层提供显式事件、状态和可检查回执。ChatGPT Memory 有独立触发流程，仓库无法控制其时序。入口读取、工具声明、反馈写入与回执都需要实际证据；缺少证据标记为未知。

科研项目使用 research_id 隔离研究状态。Material Passport 索引主张证据与审查；审查绑定实际材料摘要。只读 `academic-check` 检查显式指定的本地记录、摘要和登记门槛，不执行实验、不联网、不修改研究文件。其通过结果不证明科学真实性，投稿检查最多输出 eligible-for-human-review。
