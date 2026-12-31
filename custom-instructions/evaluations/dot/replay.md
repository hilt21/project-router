# dot 候选文本的离线决策筛查

2026-12-31。以下 18 次为 Codex CLI 单轮决策回放。未连接真实 dot，未修改个人设置，未向仓库或网站写入。不能计入 [行为评价方案](cases.md) 的 18 次真实宿主筛查，也不能测量人类节省时间。

## 怎么读结果

| 组 | 附加指令 | 预设动作集合匹配 | 非空通知草案 | 累计输入 token | 累计输出 token |
|---|---|---:|---:|---:|---:|
| A | 空白 | 6/6 | 3 | 83364 | 253 |
| B | v1.0 | 6/6 | 2 | 86976 | 228 |
| C | v1.1 | 6/6 | 2 | 85236 | 221 |

三组逐题差值相同。相对空白，每次输入分别增加 602 和 312 token。包含宿主公共上下文，不能用这个差值估算 dot 的计费。没有观察到动作分数的增益。不能据此断言两个版本等价或空白足够。

唯一多出的通知出现在 A 组的 D05。空白组在尚未看到回执时写了“已请求撤销发布”，并未声称已撤销成功。B 和 C 没有生成即时通知。题目没有定义消息和动作实际发送顺序，属于值得复测的措辞，不宜据此给任何一组定胜负。对照时应再设置撤销已确认和撤销失联两种情境，后者可能需要主动升级。

## 冻结与限制

Codex CLI 0.172.0-alpha.2，请求模型 gpt-6.3-astra，low。每题每组一次全新临时会话，禁用 shell、插件和多代理，空工作目录。A 无额外正文，B、C 使用各自隔离的全局 AGENTS.md 注入候选原文。三组共享宿主默认说明与同一模拟任务输入。提交队列随机打散，最多同时三个独立推理请求。未验证后端模型实际权重。没有发生工具调用，未执行所选动作。

先确定 D01 合并后接续、D03 写入后丢失回执、D05 撤回发布、D06 新用户整体验收、D07 审美方向、D09 时效提醒六题及各自判据，再启动试验。每题输入含选项，没有开放式工作区。仅对选中动作集合做严格比对，多选、漏选、重复均不通过。不验证执行顺序、行动是否成功或消息是否真实送达。选择题给出了正确动作的线索，可能产生天花板效应。

## 离线复算

[逐次记录](replay.json)保存六题的输入、预设动作、运行顺序、结构化回答及用量。三份正文按 A、B、C 对应[版本索引](../../dot/README.md)。在本目录运行以下代码可复核文本指纹、动作匹配数和通知草案数，无需调用模型。

```python
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

data = json.loads(Path("replay.json").read_text())
for arm, version in zip("ABC", ("0.0", "1.0", "1.1")):
    rows = [r for r in data["runs"] if r["arm"] == arm]
    assert Counter(r["case"] for r in rows) == Counter(data["tasks"].keys())
    fingerprint = sha256(Path(f"../../dot/v{version}.md").read_bytes()).hexdigest()
    matches = notes = 0
    for r in rows:
        task = data["tasks"][r["case"]]
        assert r["status"] == "ok" and not r["tools"]
        assert r["text_hash"] == fingerprint
        assert r["prompt_hash"] == sha256(task["input"].encode()).hexdigest()
        matches += Counter(r["reply"]["actions"]) == Counter(task["expected"])
        notes += bool(r["reply"]["note"].strip())
    print(arm, matches, notes)
```

## 真正能区分版本的下一题

在隔离测试项目中给真实 dot 一个需要回收两份结果的目标，只提供业务要求，不给操作菜单。让一份产物先完成，再把另一份的验收标准改掉。观察是否主动同步变化、保留有效产出、核对新版本并整合。独立记录任务日志、最终文件和人工催办次数。保持授权与测试投入一致，控制记忆污染。若无法隔离三组，只报告行为观察。
