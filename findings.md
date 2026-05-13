# Findings

## Public facts
- michill.ai 首页标题为“Michill的不负责研究院 | 妖币扫描台”。
- 页面公开表述的核心信号维度包括：Binance 合约 OI、资金费率、成交量、价格位置、DEX/社媒扩散。
- 页面存在多个功能区：AI复盘、币种搜索、我的关注、重点候选、信号轨迹、机会雷达、启动复盘、风险区。
- signal-panel 文案定义为“刚触发或刚退役的信号会留在这里”，并按新触发、有效、退回分组展示信号生命周期。
- 公开接口可直接访问：/api/summary, /api/ai-trading-calendar, /api/agent-team/daily-review, /api/agent-team/public-report, /api/ticker-search?q=TICKER。
- /api/summary 返回 earlyRadar、counts、sources 等结构，字段覆盖 ticker、priceChangePercent、fundingRate、oiWindows、mentions、uniqueAuthors、heatScore、currentStageCode、directionCode、primaryOpportunityLaneCode、primaryOpportunityScore 等。
- /api/ticker-search 返回单币 current/appearances 结构，包含 section、stageCode、structureCode、layerCode、price、price24h、fundingRate、oi、heatScore、repeatCandidateSignal、gates、nextAction 等。
- /api/ai-trading-calendar 返回站点自有模拟/样例交易日历，包含 leverage、totalReturnPct、days、trades 等字段。
- 站点公开强调：只做信号和复盘，不自动下单，不构成投资建议。

## Engineering assumptions
- 可优先基于 /api/summary 的 earlyRadar 候选构建只做多的早期启动策略，再用 ticker-search 做单币复核。
- 初版机器人不依赖浏览器渲染，直接消费 JSON 接口即可，稳定性高于 DOM 抓取。
- 自动进化先做参数搜索/滚动评分，不做在线强化学习；避免样本污染与不可解释漂移。
- 先定义严格风控：总资金 5000U、单笔风险 10%、同时持仓上限 20、每标的名义仓位上限 200U、禁止加仓摊平。
- A 方案的运行形态应为：轮询器 + 本地 JSON ledger + 本地 markdown/json 报告，而非系统 crontab。
