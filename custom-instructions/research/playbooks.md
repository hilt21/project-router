# 实践依据

以下资料供维护者判断指令应放在哪里，不参与运行时加载。

| 原始资料 | 可借鉴的做法 | 本目录的选择 |
|---|---|---|
| [Lauren Tan 的三个 Skills](https://x.com/poteto/status/2137630422595231887) · [英文镜像](https://www.teapawt.org/poteto/status/2137630422595231887) | 用 project-goals 描述成功，用 design-principles 指导取舍，用 empirical-research 检验新设想 | 将决策原则写入候选稿，无需假定宿主安装了这些技能。三项足够属于作者预测 |
| [OpenAI Harness Engineering](https://openai.com/index/harness-engineering/) | 简短入口指向详细资料，机械检查承担稳定约束 | 复制文件只含正文，审计与评测分离 |
| [Anthropic 长任务实验](https://www.anthropic.com/engineering/harness-design-long-running-apps) | 模型升级后撤掉阶段分解并重新评估 | 按模型回放旧版，验证哪些规则可以退出 |
| [Anthropic 评价方法](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 分开观察对话过程与环境最终结果 | 对“已完成”检查实际状态 |

## 证据边界

[上下文文件研究](https://arxiv.org/abs/2602.11988)发现额外上下文未普遍提高成功率，成本增加。[另一项效率研究](https://arxiv.org/abs/2601.20404)在其样本中观察到运行时间和输出消耗下降。两者指标和任务不同，不能直接推导出个人聊天指令的最佳长度。

[SkillsBench](https://arxiv.org/abs/2602.12670)观察到精选技能的平均增益。[Vercel 的 Next.js 测试](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)暴露了技能未触发的问题。后续若迁移到技能，应分别验证能否发现技能、调用后是否改善结果。
