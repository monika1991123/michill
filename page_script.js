(function () {
  const isEnglish = location.pathname === "/en" || location.pathname === "/en.html" || new URLSearchParams(location.search).get("lang") === "en";

  function installLanguageLink() {
    document.querySelectorAll(".quick-nav [data-language-link]").forEach((node) => node.remove());
    const socials = document.querySelector(".hero-socials");
    if (!socials) return;
    let link = socials.querySelector("[data-language-link]");
    if (!link) {
      link = document.createElement("a");
      link.dataset.languageLink = "true";
      link.className = "language-link";
      socials.appendChild(link);
    }
    link.href = isEnglish ? "/" : "/en";
    link.textContent = isEnglish ? "中文" : "EN";
    link.setAttribute("aria-label", isEnglish ? "切换到中文" : "Switch to English");
    link.title = isEnglish ? "切换到中文" : "Switch to English";
  }

  if (!isEnglish) {
    installLanguageLink();
    return;
  }

  document.documentElement.lang = "en";
  document.title = "Michill's Irresponsible Research Lab | Meme Coin Scanner";

  const exact = new Map([
    ["Michill的不负责研究院", "Michill's Irresponsible Research Lab"],
    ["不负责任研究院", "Irresponsible Research Lab"],
    ["MICHILL · 不负责研究院 · Binance 合约版", "MICHILL · Irresponsible Research Lab · Binance Perps"],
    ["公开测试提醒", "Public Beta Note"],
    ["总览", "Overview"],
    ["总收益", "Total Return"],
    ["AI复盘", "AI Review"],
    ["我的关注", "Watchlist"],
    ["重点候选", "Priority Candidates"],
    ["信号轨迹", "Signal Trail"],
    ["机会雷达", "Opportunity Radar"],
    ["启动复盘", "Breakout Review"],
    ["已启动复盘", "Breakout Review"],
    ["风险区", "Risk Zone"],
    ["币种搜索", "Ticker Search"],
    ["公告风险", "Announcement Risk"],
    ["过热回避", "Overheated"],
    ["等待复盘", "Waiting for review"],
    ["展开复盘", "Expand review"],
    ["收起复盘", "Collapse review"],
    ["AI已复盘", "AI reviewed"],
    ["等待AI复盘", "Waiting for AI review"],
    ["今日观察结论", "Today's Observation"],
    ["样本边界", "Sample Boundary"],
    ["风险边界", "Risk Boundary"],
    ["复盘说明", "Review Note"],
    ["可扫读要点", "Scan-Ready Points"],
    ["只看三件事", "Only Three Things"],
    ["可复盘", "Reviewable"],
    ["可复盘样本", "Reviewable Samples"],
    ["进入视野", "In Scope"],
    ["涨超10%", "Above 10%"],
    ["涨超30%", "Above 30%"],
    ["当前状态", "Current Status"],
    ["当前页面没有直接匹配的币，下一轮复盘样本增加后再看。", "No direct matches on the current page yet. Recheck after the next review adds more samples."],
    ["这组暂时没有可点击明细，等下一次复盘补齐。", "No clickable details for this group yet. The next review should fill them in."],
    ["线索来源", "Lead Source"],
    ["当前状态", "Current Status"],
    ["全部线索", "All Leads"],
    ["早期雷达", "Early Radar"],
    ["全部状态", "All Statuses"],
    ["交易窗口内", "Trading Window"],
    ["候选观察", "Candidate Watch"],
    ["等回踩确认", "Wait for Pullback"],
    ["已启动等回踩", "Started: Wait Pullback"],
    ["风险/禁入", "Risk / Blocked"],
    ["其他", "Other"],
    ["强确认跟进", "Confirmed Follow"],
    ["可小仓验证", "Small-Size Test"],
    ["风险回避", "Avoid Risk"],
    ["禁入", "Blocked"],
    ["观察中", "Watching"],
    ["候选", "Candidate"],
    ["观察", "Watch"],
    ["发现", "Discovered"],
    ["重点候选", "Priority Candidate"],
    ["小仓试错", "Small-Size Test"],
    ["等二次确认", "Wait for Confirmation"],
    ["回避", "Avoid"],
    ["退市风险", "Delisting Risk"],
    ["现价", "Price"],
    ["综合分", "Score"],
    ["热度", "Heat"],
    ["发现时间", "Found"],
    ["方向", "Bias"],
    ["偏多", "Long Bias"],
    ["偏空", "Short Bias"],
    ["中性", "Neutral"],
    ["费率", "Funding"],
    ["费率中性", "Funding Neutral"],
    ["温和正费率", "Mild Positive Funding"],
    ["温和负费率", "Mild Negative Funding"],
    ["成交额", "Volume"],
    ["量能", "Volume"],
    ["量能接力", "Volume Follow-Through"],
    ["量能正常", "Normal Volume"],
    ["信号", "Signal"],
    ["多次出现", "Repeat Hits"],
    ["高频反复", "High Repeat"],
    ["累计出现", "Seen"],
    ["历史最高", "Best Since Seen"],
    ["最近出现", "Last Seen"],
    ["用法", "Use"],
    ["二次确认", "Second Confirmation"],
    ["跟进判断", "Follow-Up Read"],
    ["先看", "Watch First"],
    ["交易许可", "Trade Permission"],
    ["方向倾向", "Directional Bias"],
    ["准备度", "Readiness"],
    ["确认", "Confirm"],
    ["启动结构", "Launch Structure"],
    ["底部/DEX/合约", "Base / DEX / Perps"],
    ["主线", "Main Line"],
    ["主线分", "Line Score"],
    ["结构", "Structure"],
    ["趋势接力", "Trend Follow-Through"],
    ["月线蓄压", "Monthly OI Pressure"],
    ["合约启动", "Perp Ignition"],
    ["区间突破", "Range Breakout"],
    ["社媒扩散", "Social Spread"],
    ["成交放大", "Volume Expansion"],
    ["低位蓄势", "Low-Base Accumulation"],
    ["高位风险", "High-Level Risk"],
    ["打开完整指标", "Open Full Metrics"],
    ["加入关注", "Add to Watchlist"],
    ["移除关注", "Remove"],
    ["四道门", "Four Gates"],
    ["发现宽 / 交易窄", "Wide Discovery / Narrow Trading"],
    ["所在层", "Layer"],
    ["风控层", "Risk Layer"],
    ["候选层", "Candidate Layer"],
    ["策略", "Policy"],
    ["交易宇宙", "Trade Universe"],
    ["早期痕迹", "Early Trace"],
    ["当前位置", "Current Window"],
    ["交易确认", "Trade Confirmation"],
    ["通过", "Pass"],
    ["未过", "Not Passed"],
    ["出现记录", "Appearance Record"],
    ["启动前基础", "Pre-Launch Base"],
    ["成交/OI", "Volume / OI"],
    ["庄家痕迹核心", "Market-Maker Trace"],
    ["OI信号", "OI Signal"],
    ["点火", "Ignition"],
    ["暂无点火", "No Ignition Yet"],
    ["6h量", "6h Volume"],
    ["6h涨幅", "6h Change"],
    ["费率状态", "Funding State"],
    ["资金费率", "Funding Rate"],
    ["1h爆仓", "1h Liq"],
    ["暂无", "N/A"],
    ["横盘", "Sideways"],
    ["放量", "Volume Burst"],
    ["搜索轨迹", "Search Trail"],
    ["输入币种，例如 ORCA / BAS / SPK", "Enter ticker, e.g. ORCA / BAS / SPK"],
    ["当前没有可显示的数据。", "No data to display right now."],
    ["关闭", "Close"],
    ["行情生成", "Market Data"],
    ["已滞后", "Stale by"],
    ["分钟", "min"],
    ["币种数", "Tickers"],
    ["主判断", "Primary Signal"],
    ["复盘更新", "Review Update"],
    ["跳转", "Jump"],
    ["起涨前进入公开观察池", "Entered public watch before breakout"],
    ["起涨前进入公开Watch池", "Entered public watch before breakout"],
    ["可小仓验证，等连续确认", "Small-size test; wait for continued confirmation"],
    ["等连续确认", "Wait for continued confirmation"],
    ["还没到跟进层，继续确认", "Not at follow-up layer yet; keep confirming"],
    ["还没到跟进层", "Not at follow-up layer yet"],
    ["信号切换", "Signal Switch"],
    ["刚触发/刚退役会保留", "New triggers / just-retired signals are kept"],
    ["反复被扫到，先复核", "Repeatedly scanned; review first"],
    ["反复被扫到", "Repeatedly scanned"],
    ["先复核", "review first"],
    ["手动加入的币不会丢", "Manually watched tickers stay here"],
    ["方向还在但位置不追", "Direction remains, but location is not chaseable"],
    ["价格未放完但OI已动", "Price has not fully expanded, but OI already moved"],
    ["过热/公告/回避", "Overheated / announcement / avoid"],
    ["过热", "Overheated"],
    ["公告", "Announcement"],
    ["回避", "Avoid"],
    ["可信", "Trusted"],
    ["生成", "Generated"],
    ["还没有关注币。你可以在任意代币卡片上点“加入关注”，它只会保存在你当前这个浏览器里。", "No watched tickers yet. Click Add to Watchlist on any token card; it is saved only in this browser."],
    ["还没有关注币", "No watched tickers yet"],
    ["你可以在任意代币卡片上点", "Click any token card"],
    ["它只会保存在你当前这个浏览器里", "It is saved only in this browser"],
    ["去重后的完整列表", "deduplicated full list"],
    ["当前来源下的", "Under the current source"],
    ["下面几个状态互斥", "The status tabs below are mutually exclusive"],
    ["数字可以相加核对", "Counts can be added up for checking"],
    ["作者", "Authors"],
    ["雷达", "Radar"],
    ["强异动", "Strong anomaly"],
    ["合约", "Perp"],
    ["加强", "strengthening"],
    ["温和负", "Mild negative"],
    ["温和正", "Mild positive"],
    ["接力", "follow-through"],
    ["成交", "Volume"],
    ["扩散", "Spread"],
    ["是早期多头燃料", "is early long fuel"],
    ["继续看", "keep watching"],
    ["和成交量是否接力", "and whether volume follows through"],
    ["时间", "Time"],
    ["早期", "Early"],
    ["出现", "Appeared"],
    ["优先", "Priority"],
    ["等待", "Wait"],
    ["出现多周期异动", "multi-period anomaly appeared"],
    ["需要继续", "needs continued"],
    ["价格和", "price and"],
    ["是否配合", "align"],
    ["仍偏多", "still long-biased"],
    ["仍", "still"],
    ["但位置已经晚", "but the location is late"],
    ["等待回踩后看", "wait for pullback, then watch"],
    ["是否不塌", "whether it holds"],
    ["低位", "Low-base"],
    ["新触发", "New Trigger"],
    ["有效", "Active"],
    ["退回", "Downgraded"],
    ["跑出来", "Winners"],
    ["全部", "All"],
    ["重启或仍有效的", "reactivated or still valid"],
    ["是否还在", "whether it is still present"],
    ["最近没有", "No recent"],
    ["可追", "Followable"],
    ["可试仓一旦掉级", "If followable/test is downgraded"],
    ["会在这里保留", "it stays here"],
    ["蓄势池", "Accumulation Pool"],
    ["升温", "Heating Up"],
    ["合约异动", "Perp Anomaly"],
    ["市场", "Market"],
    ["反复", "Repeat"],
    ["机会", "Opportunity"],
    ["资金", "Capital"],
    ["确认", "Confirmation"],
    ["发现", "Discovery"],
    ["当前位置", "Current Location"],
    ["交易", "Trading"],
    ["风控", "Risk Control"],
    ["主线", "Main Line"],
    ["高频", "High Frequency"],
    ["状态", "Status"],
    ["雷达分", "Radar Score"],
    ["首次发现", "First Discovery"],
    ["首次价格", "First Price"],
    ["当前收益", "Current Return"],
    ["强度", "Strength"],
    ["重复入池", "Repeat Pool Entries"],
    ["方向倾向", "Directional Bias"],
    ["主线分", "Main Line Score"],
    ["蓄势分", "Accumulation Score"],
    ["OI分", "OI Score"],
    ["费率状态", "Funding State"],
    ["同资产确认", "Same-Asset Confirmation"],
    ["广场帖", "Square Posts"],
    ["广场人", "Square Authors"],
    ["X帖", "X Posts"],
    ["身份", "Identity"],
    ["无DEX", "No DEX"],
    ["当前DEX", "Current DEX"],
    ["历史DEX", "Historical DEX"],
    ["主池分", "Main Pool Score"],
    ["已上线", "Listed"],
  ]);

  const phrases = [
    ["用 Binance 合约 OI、资金费率、成交量、价格位置和 DEX/社媒扩散，寻找可能提前启动的高波动机会。只做信号和复盘，不替你负责下单。", "Uses Binance perp OI, funding, volume, price location, DEX traces, and social spread to spot high-volatility setups that may be starting early. Signals and reviews only; you are responsible for your own trades."],
    ["这里只做早期资金结构、链上/社媒扩散和合约数据观察，不构成投资建议。数据可能延迟、缺失或误判，合约波动很大，请自己控制仓位和止损。", "This is only an observation dashboard for early capital structure, on-chain/social spread, and perp data. It is not investment advice. Data can be delayed, missing, or wrong; perps are volatile, so control your own size and risk."],
    ["公开展示今日观察结论、信号共性、风险提醒和数据边界；只做市场观察，不展示内部研究方向。", "Public view of today's observations, common signal traits, risk notes, and data limits. Market observation only; internal research direction is not shown."],
    ["查一个币是否进过池子、什么时候出现、当时信号和后续涨幅。适合找 ORCA/BAS/SPK 这种一闪而过的记录。", "Search whether a ticker entered the pool, when it appeared, its signal at the time, and what happened afterward. Useful for names that flashed by, such as ORCA / BAS / SPK."],
    ["你手动盯的币放最上面，只保存在当前浏览器，不会写入服务器，也不会影响其他人看到的页面。", "Tickers you manually watch appear here. They are saved only in this browser, never written to the server, and do not affect what others see."],
    ["系统当前最想让你看的币，目标是缩短决策时间。", "Tickers the system most wants you to inspect now, designed to shorten decision time."],
    ["先选发现来源，再看当前处理状态；状态数字互斥，能和全部状态对上。", "Choose the source first, then the current handling status. Status counts are mutually exclusive and should add up to All Statuses."],
    ["刚触发或刚退回的信号会留在这里，不让“可追 -> 等回踩”静默消失。", "Newly triggered or recently downgraded signals stay here, so moves from 'followable' to 'wait for pullback' do not disappear silently."],
    ["按新触发、有效和退回观察分组，方便看信号生命周期。", "Grouped by new triggers, active signals, and pullback/observation states so you can see the signal lifecycle."],
    ["把 OI、蓄势、DEX、合约、市场确认和回避合并成一个切换区，减少下滑。", "Combines OI, accumulation, DEX, perps, market confirmation, and avoid lists into one switchable area."],
    ["之前出现过、现在已经大幅启动的币，主要用于复盘和等回踩，不直接追高。", "Tickers that appeared earlier and have already broken out. Use them for review and pullback watching, not chasing."],
    ["公告风险和过热回避集中放这里；如果命中关注币，也会同步出现在我的关注里。", "Announcement risk and overheated avoid lists are collected here. If a watched ticker is hit, it will also appear in your Watchlist."],
    ["当前来源下的全部线索；下面几个状态互斥，数字可以相加核对。", "All leads under the current source. The status tabs below are mutually exclusive."],
    ["早期雷达和重点候选去重后的完整列表。", "Deduplicated list of Early Radar and Priority Candidates."],
    ["提前进入系统视野的币，重点看第一次发现时间、起点价格和当前状态。", "Tickers that entered the system early. Focus on first discovery time, entry price, and current status."],
    ["当前状态是强确认跟进或可小仓验证。", "Currently in confirmed follow-up or small-size test state."],
    ["当前状态是候选观察，还需要 OI、成交、费率继续确认。", "Currently a candidate watch. Needs more OI, volume, and funding confirmation."],
    ["方向还在，但当前位置不适合直接跟，先等回踩或二次确认。", "Direction is still there, but current location is not suitable for chasing. Wait for pullback or second confirmation."],
    ["当前状态是风险回避或禁入，不和等二次确认混在一起。", "Currently risk-avoid or blocked, separated from pullback confirmation."],
    ["暂未归入主要阶段的线索。", "Leads not yet assigned to a main status."],
    ["只看公开观察结论；信号共性集中在", "Public observation only. Signal commonality clusters around"],
    ["同时先看数据质量和风险边界。", "while checking data quality and risk boundaries first."],
    ["公开报告只展示观察结论，不构成投资建议。", "Public reports show observation conclusions only and are not investment advice."],
    ["公告、过热、低置信会优先覆盖信号。", "Announcements, overheating, and low confidence override signals first."],
    ["公开复盘只展示信号共性、样本表现和风险提醒，不替任何人下单，也不构成投资建议。", "Public review shows signal commonality, sample behavior, and risk reminders only. It does not place trades or provide investment advice."],
    ["每天北京时间 00:05 发布基础复盘；00:15 前后补充 AI 公开分析。", "Base review is published daily around 00:05 Beijing time; AI public analysis follows around 00:15."],
    ["复盘内容用于观察信号质量和风险边界，不是买卖建议。", "Review content is for observing signal quality and risk boundaries, not buy/sell advice."],
    ["发现层有核心痕迹，交易层未确认，当前位置偏风险。", "Core discovery traces are present, but trade confirmation is missing; the current location is riskier."],
    ["发现层有核心痕迹，交易层未确认，当前位置可继续观察。", "Core discovery traces are present, but trade confirmation is missing; keep watching."],
    ["发现层不足，交易层未确认，当前位置偏风险。", "Discovery evidence is weak, trade confirmation is missing, and the current location is risky."],
    ["移到风控/复盘，不追；只有回调后 OI 不塌才重新评估。", "Move to risk/review. Do not chase; reassess only after a pullback where OI does not collapse."],
    ["至少命中 DEX、蓄势或合约启动中的一条核心发现线。", "At least one core discovery line is hit: DEX, accumulation, or perp ignition."],
    ["已确认 Binance 妖币合约，允许进入后续判断。", "Confirmed as a Binance meme-coin perp, allowed into downstream checks."],
    ["当前位置已经过热、退潮或费率拥挤，只能复盘/等二次确认。", "The current location is overheated, fading, or funding-crowded; review only or wait for second confirmation."],
    ["价格、OI 和费率还没有进入明显过热/退潮。", "Price, OI, and funding are not yet clearly overheated or fading."],
    ["需要 OI1h 4%..12% 或 OI6h 8%..35%。", "Needs OI 1h between 4% and 12%, or OI 6h between 8% and 35%."],
    ["24h OI 需在 0%..45% 的合理窗口。", "24h OI should stay within a reasonable 0% to 45% window."],
    ["6h 成交额需 >= $1.2M 且 6h 量比 >= 120%。", "6h quote volume should be >= $1.2M and 6h volume ratio >= 120%."],
    ["至少需要一个非 OI 确认：成交/社媒/温和负费率/低位蓄势/强早期雷达。", "Needs at least one non-OI confirmation: volume, social, mild negative funding, low-base accumulation, or strong early radar."],
    ["当前位置不能过热、退潮或费率拥挤。", "Current location must not be overheated, fading, or funding-crowded."],
    ["DEX/社媒热度必须有成交或 OI 接力，且不能满格过热。", "DEX/social heat must be supported by volume or OI follow-through and must not be max-overheated."],
    ["价格需处在 -8% 到 18% 的交易窗口。", "Price should stay within the -8% to 18% trading window."],
    ["价格或 OI 已经启动，不再当作底部埋伏；重点看回踩时 OI 是否不塌、成交是否继续接力。", "Price or OI has already started; no longer treat it as a bottom setup. Watch whether OI holds and volume continues on pullbacks."],
    ["30d OI 相对抬升，但价格仍未完全扩散，适合放进中期观察。", "30d OI is rising relative to history, but price has not fully expanded yet; suitable for medium-term observation."],
    ["合约侧还没有形成价格、OI、成交额同步启动。", "Perp side has not yet formed synchronized price, OI, and volume ignition."],
    ["多次出现只是关注度，不是买点", "Repeat hits show attention, not a buy point"],
    ["这个币已经多次进入候选/复盘视野，说明它不是一次性噪音，值得用 OI、成交量、费率和价格位置做二次确认。", "This ticker has repeatedly entered candidate/review view, so it is not one-off noise. Use OI, volume, funding, and price location for second confirmation."],
    ["历史可信样本中，入池>=15次后涨超10%约40%，涨超30%约24%。", "In trusted historical samples, after >=15 pool entries, about 40% exceeded +10% and about 24% exceeded +30%."],
  ];

  const regexes = [
    [/(\d+(?:\.\d+)?K?)\s*个币/g, "$1 tickers"],
    [/(\d+(?:\.\d+)?K?)\s*个样本/g, "$1 samples"],
    [/(\d+(?:\.\d+)?K?)\s*个风险样本/g, "$1 risk samples"],
    [/(\d+(?:\.\d+)?K?)\s*个风险/g, "$1 risks"],
    [/(\d+(?:\.\d+)?K?)\s*个/g, "$1"],
    [/(\d+)\s*次/g, "$1x"],
    [/(\d+)\s*信号/g, "$1 signals"],
    [/提及\s*([\d.]+K?)\s*次/g, "Mentions $1"],
    [/作者\s*([\d.]+K?)\s*个/g, "Authors $1"],
    [/浏览\s*([\d.]+K?)/g, "Views $1"],
    [/累计入池\s*([\d.]+K?)\s*次/g, "Pool entries $1"],
    [/累计出现\s*([\d.]+K?)\s*次/g, "Seen $1x"],
    [/多次出现\s*([\d.]+K?)\s*次/g, "Repeat hits $1x"],
    [/发现后最高\s*([+\-]?\d+(?:\.\d+)?)%/g, "Max after discovery $1%"],
    [/当前相对发现\s*([+\-]?\d+(?:\.\d+)?)%/g, "Current vs discovery $1%"],
    [/平均最高\s*([+\-]?\d+(?:\.\d+)?)%/g, "Avg max $1%"],
    [/均高\s*([+\-]?\d+(?:\.\d+)?)%/g, "Avg max $1%"],
    [/涨超30%占比\s*([\d.]+)%/g, "Above 30% rate $1%"],
    [/涨超10%占比\s*([\d.]+)%/g, "Above 10% rate $1%"],
    [/样本\s*([\d.]+K?)/g, "Samples $1"],
    [/当前状态\s*/g, "Current status "],
    [/发现时间\s*/g, "Found "],
    [/复盘日期\s*/g, "Review date "],
    [/生成时间\s*/g, "Generated "],
    [/最高点\s*/g, "Peak "],
    [/最高\s*([+\-]?\d+(?:\.\d+)?)%/g, "Max $1%"],
    [/现价\s*\$/g, "Price $"],
    [/成交额\s*\$/g, "Volume $"],
    [/资金费率\s*/g, "Funding rate "],
    [/费率\s*/g, "Funding "],
    [/方向\s*/g, "Bias "],
    [/准备度\s*/g, "Readiness "],
    [/确认\s*/g, "Confirm "],
    [/热度\s*/g, "Heat "],
    [/综合分\s*/g, "Score "],
    [/北京时间/g, "Beijing time"],
    [/复盘/g, "review"],
    [/样本/g, "samples"],
    [/线索/g, "leads"],
    [/风险/g, "risk"],
    [/观察/g, "watch"],
  ];

  const cleanup = [
    ["等连续Confirmation", "wait for continued confirmation"],
    ["继续Confirmation", "keep confirming"],
    ["Signal切换", "Signal Switch"],
    ["Bias还在但位置不追", "Direction remains, location not chaseable"],
    ["BiasstillLong Bias", "Bias still long"],
    ["OI异动", "OI Anomaly"],
    ["Perp异动", "Perp Anomaly"],
    ["多周期异动", "multi-period anomaly"],
    ["温and负Funding", "Mild Negative Funding"],
    ["温and正Funding", "Mild Positive Funding"],
    ["andVolume量是否follow-through", " and whether volume follows through"],
    ["andVolume量继续Confirmation", " and volume continue confirming"],
    ["EarlyStructureAppeared", "Early structure appeared"],
    ["Small-Size TestPriority", "small-size test priority"],
    ["Wait回踩后看", "Wait for pullback, then watch"],
    ["待Confirmation", "Awaiting confirmation"],
    ["Sideways吸筹", "Sideways accumulation"],
    ["价格还没有明显释放", "price has not clearly expanded"],
    ["已经开始堆积", "has started building"],
    ["更接近Early埋伏窗口", "closer to an early accumulation window"],
    ["启动Volume Burst", "Launch volume burst"],
    ["Discovery至今", "Since discovery"],
    ["已Overheated", "Already overheated"],
    ["多头拥挤", "Long crowding"],
    ["启动延伸", "Extended launch"],
    ["正Funding过高", "Positive funding is too high"],
    ["多头已经拥挤", "longs are already crowded"],
    ["不把它当Early妖币Signal", "do not treat it as an early meme-coin signal"],
    ["Volume正常", "Normal volume"],
    ["当前risk偏高", "Current risk is elevated"],
    ["不追", "do not chase"],
    ["价格是否降温", "whether price cools down"],
    ["相对Volume Burst", "Relative volume burst"],
    ["负FundingWatch", "Negative funding watch"],
    ["负Funding明显", "Negative funding is clear"],
    ["可能挤空", "could squeeze shorts"],
    ["但只能按小仓或Second Confirmation处理", "but only as small-size or second-confirmation handling"],
    ["极端负Funding", "Extreme negative funding"],
    ["必须等价格/OISecond Confirmation", "must wait for price/OI second confirmation"],
    ["负Funding燃料", "Negative funding fuel"],
    ["needs continuedWatch价格andFundingalign", "needs continued watching for price/funding alignment"],
    ["Watch FirstFunding", "watch funding first"],
    ["Funding / OI and价格", "funding / OI and price"],
    ["Watch价格andFundingalign", "watch price/funding alignment"],
    ["量是否", "whether volume"],
    ["量继续", "volume continues"],
    ["提及", "Mentions"],
    ["今天Public observation only", "Today, public observation only"],
    ["只保留今日结论背后的少量重复特征, 用于判断Signal质量, 不当作买卖建议.", "Only a few repeated traits behind today's conclusion are kept for judging signal quality; not for buy/sell advice."],
    ["今日系统看见", "Today the system saw"],
    ["ReviewableSamples", "reviewable samples"],
    ["Discovery后最高涨超 10% 的Samples", "samples whose max gain after discovery exceeded 10%"],
    ["涨超 30% 的Samples", "samples above 30%"],
    ["弹性较强的共同特征是", "The strongest common trait is"],
    ["涨超 30% 占比较高的单因子是", "The single factor with a higher above-30% rate is"],
    ["命中占比", "hit rate"],
    ["只能作为reviewleads", "usable only as review leads"],
    ["Discovery后最高涨幅超过 30% 的samples", "samples whose max gain after discovery exceeded 30%"],
    ["正在搜索", "Searching"],
    ["的历史轨迹", "history"],
    ["Discovery宽 / Trading窄", "Wide discovery / narrow trading"],
    ["Trading层", "Trading Layer"],
    ["只允许Small-Size Test, 等下一轮Confirmation.", "Small-size test only; wait for the next confirmation."],
    ["公开Radar只负责Discovery和跟踪, 不代表可以买", "Public radar only handles discovery and tracking; it does not mean the ticker is buyable."],
    ["Mild negativeFunding", "Mild negative funding"],
    ["negative funding配合 OI 上升, 空头可能正在变成后续燃料.", "Negative funding plus rising OI means shorts may be turning into later fuel."],
    ["说明空头在付费", "means shorts are paying"],
    ["若 OI and volumevolume continues抬升", "if OI and volume continue rising"],
    ["容易成为Early多头燃料", "it can become early long fuel"],
    ["原始Discovery", "Raw discovery"],
    ["最近leads", "Latest lead"],
    ["原始DiscoveryTime", "Raw discovery time"],
    ["Discovery价", "Discovery price"],
    ["至今情况", "Since discovery"],
    ["Discovery后最高", "Max after discovery"],
    ["Wait后续review", "Wait for follow-up review"],
    ["当前判断", "Current read"],
    ["已记录", "Recorded"],
    ["当前池子", "Current pool"],
    ["当前Structure", "Current structure"],
    ["当前价格", "Current price"],
    ["Appeared次数", "Appearances"],
    ["只进入原始Discovery层, Wait Binance Perp价格/OI/Volume量Confirmation后才允许进入TradingCandidate.", "Only in the raw discovery layer. Enter trading candidates only after Binance perp price/OI/volume confirmation."],
    ["原始leads层", "Raw lead layer"],
    ["条记录", "records"],
    ["来源", "sources"],
    ["最近原始leads", "Latest raw lead"],
    ["首次原始Discovery", "First raw discovery"],
    ["首个leads价", "First lead price"],
    ["最新leads价", "Latest lead price"],
    ["原始事件", "Raw events"],
    ["24h量", "24h volume"],
    ["Volume量Confirmation", "volume confirmation"],
    ["Perp价格", "perp price"],
    ["价格 $", "Price $"],
    ["只进入Raw discovery层, Wait Binance perp price/OI/volume confirmation后才允许进入TradingCandidate.", "Only in the raw discovery layer. Enter trading candidates only after Binance perp price/OI/volume confirmation."],
    ["首次Raw discovery", "First raw discovery"],
    ["Mild negativeFundingis", "Mild negative funding is"],
    ["Mild positiveFunding", "Mild positive funding"],
    ["负Funding", "negative funding"],
    [" OI 和Volume", " OI and volume"],
    [" OI 和whether", " OI and whether"],
    ["和Volumewhether volumefollow-through", "and whether volume follows through"],
    ["Volume量keep confirming", "volume keeps confirming"],
    ["volume量keep confirming", "volume keeps confirming"],
    ["刚触发 / 重启或still-active signals", "Newly triggered / restarted or still-active signals"],
    ["stillActive的Signal", "still-active signals"],
    ["Watch Firstwhether", "watch whether"],
    ["presentTrading Window", "present in the trading window"],
    ["但 OI", "but OI"],
    ["也可能陷阱", "or could be a trap"],
  ];

  const simplify = [
    ["Priority Candidates", "Candidates"],
    ["Signal Trail", "Signals"],
    ["Opportunity Radar", "Radar"],
    ["Breakout Review", "Breakouts"],
    ["Ticker Search", "Search"],
    ["Current Status", "Status"],
    ["Risk Zone", "Risk"],
    ["Signal Switch", "Signal Changes"],
    ["Trading Window", "Trade Window"],
    ["关闭详情", "Close details"],
    ["币种详情", "Token details"],
    ["综合分和热度", "Score and heat"],
    ["交易评分", "Trading score"],
    ["蓄势观察", "Accumulation watch"],
    ["等待回踩", "Wait for pullback"],
    ["等回踩", "Wait for pullback"],
    ["链上预热", "On-chain warm-up"],
    ["挤空加速", "Short-squeeze acceleration"],
    ["高优先", "High priority"],
    ["禁用", "Disabled"],
    ["噪音", "Noise"],
    ["已确认", "Verified"],
    ["疑似同名", "Possible name collision"],
    ["需确认", "Needs review"],
    ["未上线", "Not listed"],
    ["已上线", "Listed"],
    ["先复盘", "Review first"],
    ["复盘用", "For review"],
    ["风险过滤", "Risk filter"],
    ["退市/下架", "Delisting"],
    ["退市风险", "Delisting risk"],
    ["下架时间", "Delisting time"],
    ["直接禁入", "Hard block"],
    ["低可信", "Low confidence"],
    ["中可信", "Medium confidence"],
    ["高可信", "High confidence"],
    ["无基准", "No baseline"],
    ["查看公告", "View notice"],
    ["官方公告", "Official notice"],
    ["公告风险", "Announcement risk"],
    ["禁止交易", "No trading"],
    ["市场", "Market"],
    ["下架", "Delist"],
    ["未映射", "Unmapped"],
    ["先review", "Review first"],
    ["review用", "For review"],
    ["Discovery记录", "Discovery record"],
    ["PerpIgnition已晚", "Perp ignition is late"],
    ["系统首次入池价", "System first pool price"],
    ["你的开仓锚点", "Entry anchor"],
    ["中Trusted", "Medium confidence"],
    ["高Trusted", "High confidence"],
    ["低Trusted", "Low confidence"],
    ["最大回撤", "Max drawdown"],
    ["启动前特征", "Pre-launch traits"],
    ["6h OI 加速", "6h OI acceleration"],
    ["24h OI 爆发", "24h OI burst"],
    ["24h 已涨", "24h already up"],
    ["底部Accumulation Pool扫描价", "Accumulation pool scan price"],
    ["启动前Volume Burst", "Pre-launch volume burst"],
    ["6hVolume follow-through", "6h volume follow-through"],
    ["广场RepeatMentions", "Square repeat mentions"],
    ["X 讨论Heating Up", "X discussion heating up"],
    ["Positive funding is too high, 说明Long crowding, 妖币Policy里PriorityAvoid同向追多.", "Positive funding is too high. Longs are crowded; avoid chasing."],
    ["Negative funding is clear, 但价格或 OI 还没配合, 可能只是弱势下跌里的空头拥挤.", "Negative funding is clear, but price/OI has not confirmed. Could be weak-trend short crowding."],
    ["Extreme negative funding但价格/OI未配合, 更像趋势弱势或陷阱, 不能直接当多头Signal.", "Extreme negative funding without price/OI confirmation. Treat as weak trend or trap, not a long signal."],
    ["negative funding已经明显, 且 OI/价格still有配合, 属于潜在挤空燃料; 只能配合仓位控制.", "Negative funding is clear and OI/price still confirm. Potential squeeze fuel; control size."],
    ["All Leads", "All"],
    ["Early Radar", "Early"],
    ["Small-Size Test", "Test"],
    ["Wait for Pullback", "Pullback"],
    ["Wait Pullback", "Pullback"],
    ["Candidate Watch", "Watch"],
    ["Wait for Confirmation", "Wait"],
    ["Wait for continued confirmation", "Wait for confirmation"],
    ["Reviewable Samples", "Reviewable"],
    ["Sample Boundary", "Sample Limits"],
    ["Risk Boundary", "Risk Limits"],
    ["Scan-Ready Points", "Key Points"],
    ["Only Three Things", "Three Points"],
    ["Public Beta Note", "Public Beta"],
    ["Add to Watchlist", "Watch"],
    ["Open Full Metrics", "Details"],
    ["Risk / Blocked", "Risk"],
    ["All Statuses", "All"],
    ["Long Bias", "Long"],
    ["Short Bias", "Short"],
    ["FundingNeutral", "Funding neutral"],
    ["Funding Neutral", "Funding neutral"],
    ["Volumefollow-through", "Volume follow-through"],
    ["Volumefollow-through", "Volume follow-through"],
    ["Volume Follow-Through", "Volume flow"],
    ["PerpIgnitionstrengthening", "Perp ignition"],
    ["Perp Ignitionstrengthening", "Perp ignition"],
    ["DiscoveryTime", "Found"],
    ["DowngradedWatch", "Downgraded"],
    ["New Trigger/Active", "New / Active"],
    ["No recentSignal Switch", "No recent signal changes"],
    ["Followable/If followable/test is downgraded, it stays here.", "Downgraded follow/test signals stay here."],
    ["Newly triggered / restarted or still-active signals, watch whether it is still present in the trading window.", "New or still-active signals. Check whether the setup is still valid."],
    ["Manually watched tickers stay here", "Saved tickers"],
    ["Not at follow-up layer yet, keep confirming", "Needs confirmation"],
    ["New triggers / just-retired signals are kept", "New or downgraded"],
    ["Repeatedly scanned; review first", "Repeated scans"],
    ["Direction remains, location not chaseable", "Wait for location"],
    ["Overheated/Announcement/Avoid", "Overheated / blocked"],
    ["Price has not fully expanded, but OI already moved", "OI moved first"],
    ["No watched tickers yet. Click any token card“Watch”, It is saved only in this browser.", "No watched tickers yet. Use Watch on any card. Saved in this browser."],
    ["Entered public watch before breakout", "Seen before breakout"],
    ["Test, wait for continued confirmation", "Test only"],
    ["Mild negative fundingis early long fuel, keep watching OI and volumewhether volumefollow-through.", "Mild negative funding can fuel upside. Check OI and volume."],
    ["Early structure appeared, small-size test priority, Wait OI and volume keeps confirming.", "Early structure. Test only; wait for OI and volume."],
    ["Trend Follow-Through: Already moving. Recheck pullbacks: OI holds, volume follows.", "Already moving. Recheck pullbacks: OI holds, volume follows."],
    ["OI Anomaly: Perp OI Appearedmulti-period anomaly, needs continuedWatchprice andFundingalign.", "OI anomaly. Wait for price, funding, and volume alignment."],
    ["Bias still long, but the location is late, Wait for pullback, then watch OI whether it holds.", "Long bias, but late. Wait for pullback and OI support."],
    ["只允许Test, 等下一轮Confirmation.", "Test only. Wait for next confirmation."],
    ["Candidate层", "Candidate layer"],
    ["放入Priority Candidate, Wait OI/Volume量把TradingConfirmation补齐.", "Candidate only. Wait for OI and volume confirmation."],
    ["放入Candidate, Wait OI/Volume把trade confirmation补齐.", "Candidate only. Wait for OI and volume confirmation."],
    ["蓄势Watch", "Accumulation watch"],
    ["Wait回踩", "Pullback"],
    ["Radar分", "Radar score"],
    ["首次Discovery", "First discovery"],
    ["Repeat入池", "Pool entries"],
    ["Bias倾向", "Bias"],
    ["Main Line分", "Line score"],
    ["同资产Confirmation", "Same-asset check"],
    ["同资产 confirmation", "Same-asset check"],
    ["同资产确认", "Same-asset check"],
    ["Funding接近Neutral, 说明Market还不拥挤, 是EarlyStructure里更舒服的区间.", "Funding is neutral. Market is not crowded yet."],
    ["Funding小幅为正, 可以接受, 但不再给多头额外加分.", "Funding is mildly positive. No extra long credit."],
    ["Mild negative fundingmeans shorts are paying", "Mild negative funding means shorts are paying"],
    ["N/AIgnition", "N/A"],
    ["未映射", "Unmapped"],
    ["Public reports show observation conclusions only and are not investment advice.", "Observation only. Not trade advice."],
    ["Public report shows observation conclusions only and is not investment advice.", "Observation only. Not trade advice."],
    ["Only a few repeated traits behind today's conclusion are kept for judging signal quality; not for buy/sell advice.", "Signal traits only. Not trade advice."],
    ["Public radar only handles discovery and tracking; it does not mean the ticker is buyable.", "Discovery only. Not a buy signal."],
    ["Only in the raw discovery layer. Enter trading candidates only after Binance perp price/OI/volume confirmation.", "Raw discovery only. Needs Binance perp confirmation."],
    ["Small-size test only; wait for the next confirmation.", "Test only. Wait for confirmation."],
    ["Core discovery traces are present, but trade confirmation is missing; the current location is riskier.", "Signal seen. Trade confirmation is not ready."],
    ["Core discovery traces are present, but trade confirmation is missing; keep watching.", "Signal seen. Keep watching."],
    ["Discovery evidence is weak, trade confirmation is missing, and the current location is risky.", "Weak signal. Trade confirmation is missing."],
    ["Move to risk/review. Do not chase; reassess only after a pullback where OI does not collapse.", "Do not chase. Recheck after pullback if OI holds."],
    ["At least one core discovery line is hit: DEX, accumulation, or perp ignition.", "Early trace found."],
    ["Confirmed as a Binance meme-coin perp, allowed into downstream checks.", "Binance perp confirmed."],
    ["The current location is overheated, fading, or funding-crowded; review only or wait for second confirmation.", "Overheated or fading. Wait for confirmation."],
    ["Price, OI, and funding are not yet clearly overheated or fading.", "Not overheated yet."],
    ["Needs OI 1h between 4% and 12%, or OI 6h between 8% and 35%.", "Needs cleaner OI confirmation."],
    ["24h OI should stay within a reasonable 0% to 45% window.", "24h OI must stay in range."],
    ["6h quote volume should be >= $1.2M and 6h volume ratio >= 120%.", "Needs stronger 6h volume."],
    ["Needs at least one non-OI confirmation: volume, social, mild negative funding, low-base accumulation, or strong early radar.", "Needs one more non-OI confirmation."],
    ["Current location must not be overheated, fading, or funding-crowded.", "Must not be overheated or fading."],
    ["DEX/social heat must be supported by volume or OI follow-through and must not be max-overheated.", "DEX/social heat needs volume or OI follow-through."],
    ["Price should stay within the -8% to 18% trading window.", "Price needs a cleaner entry window."],
    ["Price or OI has already started; no longer treat it as a bottom setup. Watch whether OI holds and volume continues on pullbacks.", "Already moving. Recheck pullbacks: OI holds, volume follows."],
    ["30d OI is rising relative to history, but price has not fully expanded yet; suitable for medium-term observation.", "30d OI is rising. Keep on medium-term watch."],
    ["Perp side has not yet formed synchronized price, OI, and volume ignition.", "Perp ignition not confirmed."],
    ["Repeat hits show attention, not a buy point", "Repeat hits show attention, not entry."],
    ["This ticker has repeatedly entered candidate/review view, so it is not one-off noise. Use OI, volume, funding, and price location for second confirmation.", "Repeatedly scanned. Check OI, volume, funding, and price before acting."],
    [/Today the system saw ([\d.]+) tickers, reviewable samples ([\d.]+), samples whose max gain after discovery exceeded 10% ([\d.]+), samples above 30% ([\d.]+)\./g, "$1 seen · $2 reviewable · $3 above 10% · $4 above 30%."],
    [/Today the system saw ([\d.]+) tickers, reviewable samples ([\d.]+), \+10% samples ([\d.]+), \+30% samples ([\d.]+)\./g, "$1 seen · $2 reviewable · $3 above 10% · $4 above 30%."],
    [/Trustedreview\s*/g, "Reviewable "],
    [/Trusted\s*review\s*/g, "Reviewable "],
    [/Reviewable\s+(\d+),\s*Above 30%\s+(\d+)\./g, "$1 reviewable · $2 above 30%."],
    [/(\d{4}-\d{2}-\d{2}) review · (\d{2}\/\d{2}) 00:\s*(\d{2}) Generated/g, "$1 · generated $2 00:$3"],
    [/(\d+)Signal\b/g, "$1 signals"],
    [/(\d+)\.\s+(\dK)/g, "$1.$2"],
    [/Test,\s*wait for continued confirmation/g, "Test only"],
    [/Not at follow-up layer yet,\s*keep confirming/g, "Needs confirmation"],
    [/(\d+)\s*天/g, "$1d"],
    [/Close详情/g, "Close details"],
    [/Score和Heat/g, "Score and heat"],
    [/Trading评分/g, "Trading score"],
    [/Priority\s*Candidate/g, "Candidate"],
    [/Priority\s*候选/g, "Candidate"],
    [/Wait\s*回踩/g, "Pullback"],
    [/Wait\s*二次确认/g, "Wait for confirmation"],
    [/Second Confirmation/g, "confirmation"],
    [/Review\s*leads/g, "review leads"],
    [/Current\s*Structure/g, "Current structure"],
    [/Funding接近Neutral.*?区间\./g, "Funding is neutral. Market is not crowded yet."],
    [/Funding小幅为正.*?加分\./g, "Funding is mildly positive. No extra long credit."],
    [/Mild negative fundingmeans/g, "Mild negative funding means"],
    [/N\/AIgnition/g, "N/A"],
    [/(\d+(?:\.\d+)?)\s*K/g, "$1K"],
    [/(\d+)\s*条/g, "$1 posts"],
    [/6hVolume follow-through/g, "6h volume follow-through"],
    [/广场RepeatMentions/g, "Square repeat mentions"],
    [/X 讨论Heating Up/g, "X discussion heating up"],
    [/Positive funding is too high.*?追多\./g, "Positive funding is too high. Longs are crowded; avoid chasing."],
    [/Negative funding is clear.*?空头拥挤\./g, "Negative funding is clear, but price/OI has not confirmed. Could be weak-trend short crowding."],
    [/Extreme negative funding.*?多头Signal\./g, "Extreme negative funding without price/OI confirmation. Treat as weak trend or trap, not a long signal."],
    [/negative funding已经明显.*?仓位控制\./g, "Negative funding is clear and OI/price still confirm. Potential squeeze fuel; control size."],
    [/只允许\s*Test.*?Confirmation\./g, "Test only. Wait for next confirmation."],
    [/Candidate层/g, "Candidate layer"],
    [/放入Priority Candidate.*?TradingConfirmation补齐\./g, "Candidate only. Wait for OI and volume confirmation."],
    [/放入Candidate.*?trade confirmation补齐\./g, "Candidate only. Wait for OI and volume confirmation."],
    [/Funding接近Neutral.*?EarlyStructure里更舒服的区间\./g, "Funding is neutral. Market is not crowded yet."],
    [/Funding小幅为正.*?多头额外加分\./g, "Funding is mildly positive. No extra long credit."],
    [/([A-Za-z]+)量/g, "$1"],
    [/TradingConfirmation/g, "trade confirmation"],
    [/([A-Za-z]+)Confirmation/g, "$1 confirmation"],
    [/([A-Za-z]+)Discovery/g, "$1 discovery"],
    [/([A-Za-z]+)Watch/g, "$1 watch"],
    [/Mild negative fundingis early long fuel.*?volumewhether volumefollow-through\./g, "Mild negative funding can fuel upside. Check OI and volume."],
    [/Early structure appeared.*?volume keeps confirming\./g, "Early structure. Test only; wait for OI and volume."],
    [/Trend Follow-Through:\s*/g, ""],
    [/OI Anomaly:.*?Fundingalign\./g, "OI anomaly. Wait for price, funding, and volume alignment."],
    [/Bias still long.*?whether it holds\./g, "Long bias, but late. Wait for pullback and OI support."],
    [/Followable\/If followable\/test is downgraded, it stays here\./g, "Downgraded follow/test signals stay here."],
    [/HeatHeating Up/g, "Heating"],
    [/MarketConfirmation/g, "Market check"],
    [/(\d+) tickers · samples whose max gain after discovery exceeded 30%\./g, "$1 tickers · above 30% after discovery."],
    [/The strongest common trait is\s*["“]?(.+?)["”]?,?\s*Samples\s*([\d.]+),?\s*Avg max\s*([+\-]?\d+(?:\.\d+)?)%\./g, (_, trait, count, pct) => `Top trait: ${trait.trim()} · ${count} samples · avg max ${pct}%.`],
    [/The single factor with a higher above-30% rate is\s*["“]?(.+?)["”]?,?\s*hit rate\s*([\d.]+)%,?\s*usable only as review leads\./g, (_, trait, hitRate) => `Best 30% hit rate: ${trait.trim()} · ${hitRate}%.`],
    [/Today, public observation only\. Signal commonality clusters around\s*/g, "Public read: focus on "],
    [/while checking data quality and risk boundaries first\./g, "Check data quality and risk first."],
    [/Base review is published daily around 00:05 Beijing time; AI public analysis follows around 00:15\./g, "Base review 00:05 Beijing. AI review around 00:15."],
  ];

  function shouldTranslateText(value) {
    const text = String(value || "");
    if (!text.trim()) return false;
    if (/[\u4e00-\u9fff]/.test(text)) return true;
    return simplify.some(([from]) => {
      if (from instanceof RegExp) {
        from.lastIndex = 0;
        return from.test(text);
      }
      return text.includes(from);
    });
  }

  function translateText(value) {
    let text = String(value || "");
    for (const [from, to] of phrases) {
      text = text.split(from).join(to);
    }
    for (const [from, to] of exact) {
      text = text.split(from).join(to);
    }
    for (const [pattern, to] of regexes) {
      text = text.replace(pattern, to);
    }
    for (const [from, to] of cleanup) {
      text = text.split(from).join(to);
    }
    for (const [from, to] of simplify) {
      text = from instanceof RegExp ? text.replace(from, to) : text.split(from).join(to);
    }
    return text
      .replace(/，/g, ", ")
      .replace(/；/g, "; ")
      .replace(/。/g, ". ")
      .replace(/：/g, ": ")
      .replace(/、/g, " / ")
      .replace(/（/g, " (")
      .replace(/）/g, ") ")
      .replace(/「/g, "\"")
      .replace(/」/g, "\"")
      .replace(/\s+([,.;:])/g, "$1")
      .replace(/([,.;:])(?=\S)/g, "$1 ")
      .replace(/\s{2,}/g, " ")
      .replace(/(\d{1,2}):\s+(\d{2})/g, "$1:$2")
      .replace(/(\d)\.\s+(\d)/g, "$1.$2")
      .trim();
  }

  function applyStaticCopy() {
    const setText = (selector, text) => {
      const node = document.querySelector(selector);
      if (node) node.textContent = text;
    };
    const setHtml = (selector, html) => {
      const node = document.querySelector(selector);
      if (node) node.innerHTML = html;
    };
    setText(".eyebrow", "MICHILL · BINANCE PERPS RADAR");
    setText(".hero-copy h1", "Michill Radar");
    setText(".hero-copy .sub", "Tracks OI, funding, volume, price, DEX, and social traces. Signal review only. No trade advice.");
    setText(".public-note strong", "Public Beta");
    const publicNote = document.querySelector(".public-note span");
    if (publicNote) publicNote.textContent = "Data may lag or be wrong. Manage your own risk.";
    const navLabels = ["Overview", "AI Review", "Watchlist", "Candidates", "Signals", "Radar", "Breakouts", "Risk", "Search"];
    document.querySelectorAll(".quick-nav a:not([data-language-link])").forEach((node, index) => {
      if (navLabels[index]) node.textContent = navLabels[index];
    });
    setText("#daily-review-panel h2", "AI Review");
    setText("#daily-review-panel .section-head p", "Daily public readout: signal quality, shared traits, and risk limits.");
    setText("#ticker-search-panel h2", "Search");
    setText("#ticker-search-panel .section-head p", "Check when a ticker entered the pool and what happened after.");
    const input = document.querySelector("#ticker-search-input");
    if (input) input.placeholder = "Enter ticker, e.g. ORCA / BAS / SPK";
    setText("#ticker-search-form button", "Search");
    setText("#watchlist-panel h2", "Watchlist");
    setText("#watchlist-panel .section-head p", "Saved only in this browser.");
    setText("#opportunities-panel h2", "Candidates");
    setText("#opportunities-panel .section-head p", "The shortest list to inspect first.");
    setText("#signal-panel h2", "Signals");
    setText("#signal-panel .section-head p", "New, active, and downgraded signals.");
    setText("#radar-panel h2", "Radar");
    setText("#radar-note", "Switch between OI, DEX, volume, perps, market checks, and risk.");
    setText("#breakout-review-panel h2", "Breakouts");
    setText("#breakout-review-panel .section-head p", "Already moved. Review only; wait for pullbacks.");
    setText("#risk-panel h2", "Risk");
    setText("#risk-panel .section-head p", "Announcements, overheated names, and hard avoids.");
    setText("#risk-panel .risk-stack > div:nth-child(1) h3", "Announcement Risk");
    setText("#risk-panel .risk-stack > div:nth-child(2) h3", "Overheated");
    setHtml("#empty-template", '<div class="empty">No data to display right now.</div>');
    const close = document.querySelector(".token-drawer-close");
    if (close) close.textContent = "Close";
    installLanguageLink();
  }

  function translateAttributes(root) {
    const nodes = root.querySelectorAll ? root.querySelectorAll("[aria-label], [placeholder], [title], [alt]") : [];
    nodes.forEach((node) => {
      ["aria-label", "placeholder", "title", "alt"].forEach((name) => {
        const value = node.getAttribute(name);
        if (!value) return;
        const translated = translateText(value);
        if (translated && translated !== value) node.setAttribute(name, translated);
      });
    });
  }

  const blockedTags = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "SVG", "PATH"]);
  function translateTree(root = document.body) {
    if (!root) return;
    translateAttributes(root.nodeType === Node.ELEMENT_NODE ? root : document.body);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const parent = node.parentElement;
        if (!parent || blockedTags.has(parent.tagName)) return NodeFilter.FILTER_REJECT;
        if (!node.nodeValue || !shouldTranslateText(node.nodeValue)) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((node) => {
      const translated = translateText(node.nodeValue);
      if (translated && translated !== node.nodeValue.trim()) node.nodeValue = node.nodeValue.replace(node.nodeValue.trim(), translated);
    });
  }

  let queued = false;
  function scheduleTranslate() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      applyStaticCopy();
      translateTree(document.body);
    });
  }

  applyStaticCopy();
  translateTree(document.body);
  new MutationObserver(scheduleTranslate).observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
  });
})();
