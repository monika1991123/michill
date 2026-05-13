# Michill Signal Bot

一个基于 https://michill.ai 公开 JSON 接口的早期热门代币发现 + 模拟交易机器人。

项目路径：/home/agentuser/workspace/michill-signal-bot

## 当前能力
- 抓取 /api/summary 与 /api/ticker-search
- 用 CONTRACT_START + LONG + OI/Funding/Price Window 做候选过滤
- 输出 top candidates 到 artifacts/latest_candidates.json
- 5000U 模拟账户头寸 sizing
- 参数网格自动进化
- 定时巡检 run_monitor.py
- 本地 paper ledger: state/paper_ledger.json
- 每轮报告：reports/latest_signal_report.md 与 reports/latest_signal_report.json
- 每轮原始快照：snapshots/summary_*.json
- 退出引擎：stop_loss / take_profit_1 / take_profit_2 / stale_signal / timeout
- 冷却机制：平仓后 cooldowns，默认 6 小时，冷却期内禁止重复入场

## 风控
- 初始权益：5000U
- 单笔风险：10%
- 单标的最大名义仓位：200U
- 最大并发持仓：20
- 禁止 martingale / revenge trading / averaging down
- 当前仅 paper/backtest，不接 live

## 运行
1. cd /home/agentuser/workspace/michill-signal-bot
2. python3 -m venv .venv
3. . .venv/bin/activate
4. pip install -r requirements.txt
5. 单次巡检：python run_monitor.py --workdir /home/agentuser/workspace/michill-signal-bot --once
6. 常驻每5分钟：python run_monitor.py --workdir /home/agentuser/workspace/michill-signal-bot --interval 300
7. 候选抓取：python run_bot.py
8. 参数进化：python -m michill_bot.backtest
9. 测试：pytest -q

## 关键文件
- michill_bot/client.py
- michill_bot/strategy.py
- michill_bot/simulator.py
- michill_bot/ledger.py
- michill_bot/runner.py
- michill_bot/backtest.py
- run_monitor.py
- strategy_spec.md
- findings.md

## 已知边界
- 旧 state 会自动迁移到包含 opened_at/tp1_hit 的新 schema，但旧持仓若没有 opened_at，timeout 规则暂时不会追溯触发。
- 当前 stale_signal 主要依赖 summary 当前轮还能否提供 ticker 的 stage/layer 语义；若 ticker 完全消失，仅保守持仓，不做强制退场。
- 当前没有 Telegram/消息通知；输出仍以本地文件为主。
- 当前回测仍是快照近似，不是严格逐时序撮合回测。
