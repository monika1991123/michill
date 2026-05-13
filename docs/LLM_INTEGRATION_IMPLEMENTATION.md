# Michill Signal Bot LLM 接入方法与实现过程

## 1. 文档目的

本文档用于说明 `michill-signal-bot` 项目中，大语言模型（LLM）是如何从零接入到现有交易系统中的，包括：

- 接入目标
- 整体架构
- 核心模块职责
- 关键实现步骤
- 风控与执行约束
- token 节流策略
- 复盘记忆机制
- 启动与验证方法

这份文档偏向工程实现说明，适合后续维护、交接和继续迭代开发。

---

## 2. 接入目标

本次 LLM 接入不是为了替代所有已有系统，而是在现有 paper trading 框架之上，引入一个可控、可回滚、受硬风控约束的“主观决策层”。

目标分为三个阶段：

### 2.1 Phase 1：风险基础设施

先补齐 paper trading 系统本身的风险状态管理能力，包括：

- 初始权益
- 峰值权益
- 日内基准权益
- 连亏统计
- 运行模式状态

目的：让后续 LLM 决策始终运行在可审计、可保护的账户框架中。

### 2.2 Phase 2：LLM Shadow 接入

先让 LLM 参与“观察”，不真正执行交易。

目的：

- 验证模型调用稳定性
- 验证 JSON 输出结构
- 验证 prompt 是否可控
- 验证和现有 runner 的整合方式

### 2.3 Phase 3：LLM Paper Active

在硬风控和执行约束下，让 LLM 真正参与模拟盘交易决策：

- `BUY`
- `SELL`
- `REDUCE`
- `HOLD / SKIP`

目的：

- 让系统进入“可执行的自主决策”状态
- 保持风险边界明确
- 保证所有动作可测试、可解释、可回滚

---

## 3. 整体架构

LLM 并不是直接嵌进下单逻辑，而是被放在一个受控的中间层。

整体链路如下：

```text
市场数据 -> runner.py -> 候选筛选/持仓状态/风险状态 -> DecisionEngine -> LLM
     -> 结构化动作 JSON -> runner.py 执行裁决 -> PaperLedger 更新 -> 报告/通知/记忆写入
```

在这个架构中：

- `runner.py` 是总调度器
- `DecisionEngine` 负责 prompt 组织与响应解析
- `decision_schema.py` 负责严格校验
- `risk_guard.py` 负责硬风险边界
- `ledger.py` 负责 paper 账户状态
- `evolution_runtime.py` 负责策略演化与复盘记忆

LLM 的角色不是“直接执行者”，而是：

> **受控的结构化建议提供者**

真正是否执行，由 runner 和风控系统决定。

---

## 4. 核心文件与职责

### 4.1 `michill_bot/config.py`

负责读取 `config.yaml` 中的模型配置：

- 默认模型名
- provider
- `base_url`
- `api_key_env`
- `timeout_seconds`

作用：将模型配置从代码里抽离，便于切换供应商或模型版本。

### 4.2 `michill_bot/llm_client.py`

封装 OpenAI-compatible 接口请求。

主要职责：

- 读取 API key
- 构造 `/chat/completions` 请求
- 返回标准化响应对象

这样上层不需要关心 HTTP 细节。

### 4.3 `michill_bot/decision_schema.py`

负责解析并校验 LLM 输出 JSON。

它保证：

- 动作必须合法
- 字段必须完整
- `confidence` 必须在合法范围内
- 非 JSON / 非法结构直接 fallback

这是防止模型“自由发挥”的关键边界层。

### 4.4 `michill_bot/decision_engine.py`

负责：

- 构造 prompt
- 压缩上下文
- 调用 LLM
- 解析输出
- 在失败时返回 fallback 决策

它并不直接下单，只负责把市场状态转成模型可消费上下文。

### 4.5 `michill_bot/ledger.py`

负责 paper trading 账户状态。

扩展后的关键字段包括：

- `initial_equity`
- `peak_equity`
- `daily_baseline_equity`
- `daily_baseline_date`
- `loss_streak`
- `mode`

同时负责：

- 记录 entry
- 记录 exit / reduce
- 更新 cash / equity
- 同步风控标记
- 持久化到账户文件

### 4.6 `michill_bot/risk_guard.py`

负责构建账户风险状态并决定是否允许继续扩张风险。

主要输出：

- 是否 blocked
- 当前 mode
- 风险原因
- drawdown / loss streak / exposure 等状态

### 4.7 `michill_bot/runner.py`

这是整个系统的主流程入口。

负责：

- 拉取市场 summary
- 筛选 candidates
- 计算 exit rules
- 调用 LLM 决策
- 执行 BUY / SELL / REDUCE
- 写 journal
- 写 report
- 发 Telegram
- 生成 LLM 复盘记忆

### 4.8 `michill_bot/evolution_runtime.py`

负责两类能力：

- 策略升级 / 回滚运行时
- LLM 复盘记忆运行时

其中 LLM 复盘记忆部分负责：

- 从 exit 事件生成 memory
- 读取 memory
- 按相关性筛选 memory

---

## 5. LLM 接入的实现过程

## 5.1 先接入配置层

第一步不是写 prompt，而是先让模型成为一个“可配置外部依赖”。

做法：

- 新增 `config.py`
- 读取 `config.yaml`
- 支持 `base_url`、`OPENAI_API_KEY`、timeout

原因：

- 便于替换模型供应商
- 便于部署环境切换
- 避免硬编码配置

## 5.2 封装模型客户端

第二步新增 `llm_client.py`，屏蔽 HTTP 实现细节。

原因：

- `DecisionEngine` 不应该直接写请求逻辑
- 便于测试时 mock
- 便于以后支持多模型、多 provider

## 5.3 定义严格输出 Schema

第三步通过 `decision_schema.py` 定义模型输出格式。

模型必须返回标准 JSON，例如：

```json
{
  "actions": [
    {
      "action": "BUY",
      "ticker": "AAA",
      "confidence": 0.81,
      "thesis": "momentum",
      "invalidation": "funding spike",
      "requested_stop_loss_pct": 0.08,
      "requested_take_profit_pct": 0.2,
      "holding_horizon": "8h",
      "risk_note": "small size",
      "experiment_tag": "exp-1"
    }
  ],
  "notes": "ok"
}
```

原因：

- 防止 LLM 返回自然语言废话
- 提高自动执行安全性
- 便于测试和审计

## 5.4 先做 Shadow 模式

接入初期，LLM 并不参与交易执行，只输出建议。

Runner 在 `shadow` 模式下会：

- 收集候选和持仓状态
- 调用 LLM
- 把结果写入报告
- 但不执行买卖

原因：

- 先验证模型行为是否稳定
- 降低接入风险
- 便于对照人类规则与模型建议

## 5.5 再切换到 Paper Active

等 Shadow 稳定后，才开启 `paper_active`。

在 `paper_active` 下：

- `BUY` 只允许从候选池中选择
- `SELL` / `REDUCE` 只允许对已有持仓执行
- `confidence < 0.6` 的动作不执行
- 还必须通过风控与仓位校验

原因：

- 避免模型越权
- 保持交易边界清晰
- 让模型只在“允许范围内自主”

---

## 6. 决策上下文是如何组织的

当前送给模型的上下文不是原始全量 summary，而是压缩过的结构化数据。

### 6.1 候选标的

最多保留前 5 个候选，字段包括：

- `ticker`
- `price`
- `stage`
- `lane_score`
- `bot_score`
- `funding_rate`
- `oi_h1`
- `oi_h24`

### 6.2 持仓信息

最多保留前 10 个持仓，字段包括：

- `entry_price`
- `last_price`
- `qty`
- `notional`
- `stop_price`
- `signal_score`
- `unrealized_pnl_pct`
- `tp1_hit`

### 6.3 风控上下文

包括：

- 是否 blocked
- 当前风险 mode
- 日内回撤
- 总回撤
- 连亏次数
- 持仓数
- 暴露比例
- 最大单仓占比

### 6.4 策略状态

包括：

- 当前 stage
- score
- baseline_score
- 关键参数子集

### 6.5 复盘记忆

最新实现中，LLM 还会收到最多 5 条相关复盘记忆：

- 亏损经验
- 风险提示
- 成功模式偏好

这样模型不只是看“这一轮”，而是会参考近期经验。

---

## 7. 风控与执行约束

这部分是整个 LLM 接入中最重要的安全设计。

即便模型想做某件事，也不代表可以执行。

### 7.1 风控硬闸门

由 `risk_guard.py` 控制，包括：

- 日亏损限制
- 总回撤限制
- 软退化模式
- 最大回撤保护
- 连亏限制

### 7.2 仓位边界

当前默认：

- 模拟本金：`5000U`
- 单笔风险预算：`10%` 权益
- 单标的最大名义仓位：`200U`
- 最大并发持仓：`20`

### 7.3 LLM 动作授权范围

- `BUY`
  - 只能买候选池中的标的
- `SELL`
  - 只能卖已有持仓
- `REDUCE`
  - 只能减已有持仓
- `HOLD / SKIP`
  - 不执行交易动作

### 7.4 最终执行裁决

`runner.py` 会在收到 LLM 动作后做最终裁决：

- 动作是否合法
- 是否低置信度
- 是否有对应持仓/候选
- 是否满足风控和仓位约束

因此模型不是直接交易，而是：

> **在约束内表达主观判断，由执行层决定能否落地。**

---

## 8. token 节流是怎么做的

由于 LLM 按轮调用会消耗 token，所以接入过程中专门做了两轮节流优化。

### 8.1 上下文压缩

不把全量 summary 和全量持仓直接塞给 LLM，而是只给最关键字段。

效果：

- 降低 prompt token
- 提升响应稳定性
- 降低模型跑偏概率

### 8.2 心跳轮次跳过 LLM

当满足以下条件时，直接跳过 LLM 调用：

- 没有新候选
- 没有退出动作
- 风险模式没有变化
- 快照无显著变化

系统会直接返回：

- `skipped_heartbeat_no_change`

效果：

- 避免无意义轮询烧 token
- 保持功能不变的前提下明显降低成本

---

## 9. 复盘记忆是怎么接入的

这是本次接入中的第二层演进。

目标不是训练模型，而是让模型带着最近经验继续决策。

### 9.1 memory 文件

新增：

- `state/llm_memory.jsonl`

每条 memory 都来自真实的平仓事件。

### 9.2 记忆生成方式

当前使用规则化生成，不额外调用 LLM。

例如：

- 止损亏损 -> `avoid`
- 失效/超时 -> `risk`
- 止盈成功 -> `prefer`
- LLM 主动减仓/卖出 -> `risk`

原因：

- 更省 token
- 更稳定
- 更易测试

### 9.3 记忆如何被使用

每轮决策前：

- 读取 memory 文件
- 按 ticker、持仓、亏损、risk 标签等打分
- 取最相关的 5 条
- 注入到 LLM 上下文

效果：

- 避免短期内重复犯错
- 对近期有效 setup 保留偏好
- 增强“经验性”而不增加太多成本

---

## 10. 策略进化是如何和 LLM 接入配合的

LLM 决策层和策略进化层是两套协同系统。

### 10.1 LLM 决策层

负责每轮：

- 看市场
- 看风险
- 看持仓
- 看复盘记忆
- 产出动作建议

### 10.2 策略进化层

由 `daily_evolution.py` + `evolution_runtime.py` 负责：

- 回测产生 candidate
- 候选进入 paper 阶段
- 满足样本数后 promoted
- 近期退化则 rollback

所以当前系统不是“模型自己训练自己”，而是：

> **LLM 负责当轮交易判断，策略系统负责长期升级/回滚。**

---

## 11. 启动方法

项目已经支持一键脚本启动。

### 11.1 启动全部服务

```bash
./start_all.sh
```

### 11.2 查看状态

```bash
./status_all.sh
```

### 11.3 停止全部服务

```bash
./stop_all.sh
```

---

## 12. 如何验证 LLM 已成功接入

可以从以下几个层面验证。

### 12.1 配置层

确认：

- `.env` 中存在 `OPENAI_API_KEY`
- `.env` 中设置了 `MICHILL_DECISION_MODE=paper_active`
- `config.yaml` 中配置了 `base_url`

### 12.2 运行结果

执行：

```bash
python run_monitor.py --workdir . --once
```

检查输出中是否有：

- `llm_decision`
- `mode = shadow / paper_active`
- `enabled = True`

### 12.3 报告文件

检查：

- `reports/latest_signal_report.json`
- `reports/latest_signal_report.md`

查看其中是否有：

- `llm_decision`
- `llm_memories`

### 12.4 状态文件

检查：

- `state/trade_journal.jsonl`
- `state/llm_memory.jsonl`

如果有 exit 后自动生成 memory，说明复盘记忆已经接入成功。

### 12.5 测试验证

执行：

```bash
.venv/bin/python -m pytest -q
```

当前回归状态应为全通过。

---

## 13. 实现过程中的关键设计原则

整个 LLM 接入过程，遵循了以下原则：

### 13.1 先风控，后智能

风险基础必须先于模型接入建立，否则模型决策无法被安全约束。

### 13.2 先 Shadow，后 Active

任何主观智能都先以观察模式验证，再进入可执行模式。

### 13.3 结构化优先

LLM 输出必须是严格 JSON，不能依赖自然语言理解执行交易。

### 13.4 执行层裁决优先

模型只能建议，执行层必须复核。

### 13.5 成本可控

通过上下文压缩、心跳跳过、规则化复盘，降低 token 消耗。

### 13.6 经验可累积

通过 `llm_memory.jsonl` 让系统形成“近期经验记忆”，使 LLM 不再只做单轮判断。

---

## 14. 当前成果总结

截至当前版本，项目已经具备以下能力：

- 可配置的 OpenAI-compatible LLM 接入
- 严格 JSON 决策结构
- `shadow` 模式观察
- `paper_active` 模式执行
- 硬风控与仓位约束
- token 节流
- exit 后结构化复盘记忆
- 决策前相关记忆注入
- 一键启动与状态管理
- 全量测试回归保障

也就是说，当前系统已经从传统 paper bot 进化为：

> **带硬风控、带复盘记忆、可执行、可演化的 LLM 自主模拟交易系统。**

---

## 15. 后续推荐演进方向

后续最值得继续做的方向包括：

- 每日总结型长期记忆
- 更高 paper 样本门槛
- 更细粒度的回滚评分
- 按市场 regime 分层记忆检索
- 记忆衰减与淘汰机制
- 交易复盘的可视化报表

如果继续迭代，建议优先从“长期记忆”和“更稳的 promoted / rollback 评价体系”入手。
