# Michill Signal Bot 自动进化机器人计划

目标：基于 https://michill.ai/#signal-panel 构建一个早期热门代币发现与模拟交易机器人，初始模拟资金 5000U，执行路径严格遵守 backtest -> paper trading -> live。

项目目录：/home/agentuser/workspace/michill-signal-bot

阶段：
1. 站点/数据源勘察
2. 策略与风险模型定义
3. TDD 实现采集器、评分器、回测器、模拟账户
4. 自动进化参数搜索与报告
5. 定时巡检、paper ledger、每5分钟信号输出
6. 退出引擎与冷却机制
7. 验证与交付

本阶段细化：
- exit reason: stop_loss / take_profit_1 / take_profit_2 / stale_signal / timeout
- TP1 命中后减半；TP2 命中后清仓
- 平仓后写入 cooldowns，默认 6 小时
- 若 stageCode=AVOID 或 layerCode=RISK，则 stale_signal exit
- runner 每轮先处理 exits，再处理新 entries

约束：
- 默认仅做模拟盘，不接真实交易
- 禁止 martingale / revenge trading / 无界补仓 / reckless leverage
- 所有结论区分 public facts 与 engineering assumptions
