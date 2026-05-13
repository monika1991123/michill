# LLM进化准则说明书

## 1. 总体原则

当前系统的“进化”不是训练模型参数，而是两层协同：

- 交易层：LLM 负责在 `shadow` 或 `paper_active` 模式下输出结构化动作。
- 策略层：系统根据回测、模拟盘表现、以及复盘记忆决定是否升级、保留或回滚策略。

核心价值观：

- 优先保命，再争取收益
- 没有足够证据时优先不交易
- 任何 LLM 动作都必须经过硬风控与执行授权
- 通过复盘记忆减少重复犯错

## 2. LLM 每轮决策准则

每轮决策时，LLM 会看到以下压缩后的上下文：

- 候选标的（最多 5 个）
- 当前持仓（最多 10 个）
- 风控状态（模式、回撤、连亏、暴露）
- 当前策略状态（stage、score、关键参数）
- 最近相关复盘记忆（最多 5 条）

LLM 必须返回严格 JSON，并为每个动作提供：

- `action`
- `ticker`
- `confidence`
- `thesis`
- `invalidation`
- `requested_stop_loss_pct`
- `requested_take_profit_pct`
- `holding_horizon`
- `risk_note`
- `experiment_tag`

执行层额外约束：

- `BUY` 只能买候选池中的标的
- `SELL` / `REDUCE` 只能作用于已有持仓
- `confidence < 0.6` 的动作会被忽略
- 所有动作仍需满足硬风控和仓位限制

## 3. 复盘记忆机制

### 3.1 记忆来源

系统在每次平仓后，根据 exit journal 自动生成结构化复盘记忆，并写入：

- `state/llm_memory.jsonl`

### 3.2 每条记忆包含的信息

每条记忆至少包含：

- 时间戳
- ticker
- 盈亏结果（win / loss / flat）
- realized_pnl / realized_pnl_pct
- 持仓时长
- exit_reason
- entry_signal_score
- market_snapshot（stage / funding / OI / lane）
- lesson
- lesson_type
- confidence

### 3.3 lesson_type 含义

- `avoid`
  - 表示该模式近期带来亏损，后续应降低优先级
- `risk`
  - 表示该模式风险扩散明显，需要更高确认门槛
- `prefer`
  - 表示该模式近期表现有效，可保留更高观察优先级

### 3.4 当前复盘准则

规则生成，不额外消耗 LLM token：

- 止损亏损：生成 `avoid`
- 失效退出 / 超时退出：生成 `risk`
- 止盈成功：生成 `prefer`
- LLM 主动减仓 / 卖出：生成 `risk`
- 一般盈利：生成 `prefer`
- 一般亏损：生成 `avoid`

### 3.5 记忆检索准则

每轮决策前，系统从 `llm_memory.jsonl` 里挑选最多 5 条最相关记忆：

- 同 ticker 优先
- 当前持仓相关优先
- 亏损记忆优先于盈利记忆
- `risk` 类型略高优先级
- 时间更新的记录优先

这些记忆会作为 `llm_memories` 注入决策上下文，帮助 LLM：

- 回避近期重复出错的 setup
- 保留近期有效 setup 的偏好
- 更重视 invalidation 和风险扩散

## 4. 策略升级准则

每日进化由 `daily_evolution.py` 驱动。

### 4.1 候选策略生成

每天运行回测进化，选取最优候选：

- `candidate.score = best['objective']`
- `candidate.params = best['params']`

### 4.2 进入 paper candidate 的条件

新候选参数只有在满足以下条件时才进入 paper：

- `candidate.score - current.score >= 0.03`

也就是：

- 至少比当前活跃策略高 0.03，才值得进入模拟盘验证

### 4.3 paper candidate 的验证规则

进入 paper 后，策略会保存为 `paper_candidate_strategy.json`，并要求：

- `paper_trade_target = 3`
- 只有累计达到足够 entry 数量，才允许 promoted

### 4.4 promoted 升级条件

当以下条件成立时：

- `paper_trade_count >= paper_trade_target`

系统会把 paper 策略升级为：

- `active_strategy.json`
- `promoted_strategy.json`

并删除旧的 `paper_candidate_strategy.json`

## 5. 回滚准则

系统用近期 paper 表现与 baseline 进行比较：

- `degradation = (baseline_score - recent_score) / baseline_score`

当前回滚阈值：

- `ROLLBACK_THRESHOLD = 0.08`

也就是：

- 如果近期表现相对 baseline 恶化达到 8% 及以上，则触发回滚判断

附加条件：

- 当前必须处于 `promoted`
- 必须存在已 promoted 的策略文件
- 最近必须有至少 1 笔 exit 交易

## 6. 当前体系的优点

- 风险优先，结构保守
- 所有状态可审计、可回滚
- 新策略不会直接上位，而是先经 paper 验证
- 复盘记忆可在不显著增加 token 的情况下提供经验修正

## 7. 当前体系的局限

- 复盘记忆仍是规则生成，不是深层认知学习
- paper 样本数仍偏少
- 回滚评分还比较粗糙
- 尚未做市场 regime 分层记忆

## 8. 推荐后续演进方向

后续可继续增强：

- 增加每日总结型长期记忆
- 提高 paper 样本阈值到 10~20 笔
- 回滚评分加入回撤、稳定性、收益分布
- 按不同市场 regime 分层检索复盘记忆
- 对复盘记忆做衰减和淘汰策略
