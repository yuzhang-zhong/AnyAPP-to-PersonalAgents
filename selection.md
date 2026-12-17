# How the 30 apps were chosen

[简体中文](selection.zh-CN.md)

Checked 15 December 2026. Connector status changes quickly; `catalog/_excluded.json` and each blueprint's `app.checked` carry the date.

## The selection rule

An app is in the catalog only if all five of these hold:

1. **Highly used.** Many people use it in China, the United States or worldwide, with a sourced figure where one exists.
2. **No official connector.** No official MCP server or agent connector was found as of 15 December 2026. Where one exists, use it; a rebuilt copy would be worse than the real thing.
3. **The value is not other people.** Its value is not other users, live inventory or payments. An app such as WeChat is valuable because of its network, and an agent cannot rebuild a network.
4. **It has a local feel but needs content synthesis and several steps.** It feels like one person's own business, yet behind it someone has to research, write, render, remember and deliver on a rhythm.
5. **One distinct behavior each.** Every app maps to a different agent behavior, so the 30 do not repeat each other.

"None found" means a search was run and found nothing. It is not proof of absence.

## The 30 apps and the evidence

Usage figures are copied from the research notes with their period. Weak figures are marked as such: "not disclosed", "unverified", "low confidence", "company-wide". For 8 of the 30 no reliable usage figure was found (Dedao, Toutiao, Xiachufang, Zuoyebang, Jianying, Jiakao Baodian, Google Translate, Google News). They are included because they are widely known, not because of a number on this page.

| App | Region | Usage (period) | Source | Official connector |
|---|---|---|---|---|
| Ximalaya (喜马拉雅) `ximalaya` | CN | Not disclosed for 2026. A press report cites 303 million monthly users "at peak", undated, with no data source named. | [www.tmtpost.com](https://www.tmtpost.com/7990904.html) | None found. |
| Dedao (得到) `dedao` | CN | Unverified. No figure found. | none | None found (one search only). |
| Toutiao (今日头条) `toutiao` | CN | Unverified. QuestMobile coverage from autumn 2026 discusses its rank among Douyin Group apps but gives no figure. | [tech.ifeng.com](https://tech.ifeng.com/c/8xkaFAf8ygA) | None found (light search). |
| Bilibili (哔哩哔哩) `bilibili` | CN | 394 million monthly and 124 million daily active users (company, Q3 2026). QuestMobile counts 235 million for the app alone (monthly average, January to October 2026). | [finance.eastmoney.com](https://finance.eastmoney.com/a/202611263940665780.html), [www.digitaling.com](https://www.digitaling.com/articles/1643879.html) | No official server found. Community servers exist. |
| Xiaohongshu (小红书) `xiaohongshu` | CN | 245 million monthly active users (QuestMobile, monthly average, January to October 2026). 122 million daily in May 2026 (QuestMobile via Nomura). | [www.digitaling.com](https://www.digitaling.com/articles/1643879.html), [m.gelonghui.com](https://m.gelonghui.com/p/5546176) | No official server found. A well-known community server exists. |
| Zhihu (知乎) `zhihu` | CN | Monthly active users not disclosed. 14.1 million average monthly subscribing members (Q3 2026). | [stock.10jqka.com.cn](https://stock.10jqka.com.cn/20261124/c682171617.shtml) | Zhihu has an official data open platform and a command-line tool. An official MCP server was not confirmed. |
| Keep `keep` | CN | 18.6 million average monthly active users (first half of 2026, down from 22.5 million). | [stock.10jqka.com.cn](https://stock.10jqka.com.cn/20260824/c679229249.shtml) | None found. |
| Xiachufang (下厨房) `xiachufang` | CN | Unverified. Not searched individually. | none | Not searched individually. |
| Baicizhan (百词斩) `baicizhan` | CN | About 18.5 million active users (end of September 2026). Low confidence: a self-media post citing an unnamed data platform. | [tech.ifeng.com](https://tech.ifeng.com/c/8wgP7j0esXS) | None found. |
| Zuoyebang (作业帮) `zuoyebang` | CN | Unverified. A 2026 article says "over 100 million users" with no date or period. | [www.huxiu.com](https://www.huxiu.com/article/4871959.html) | None found. |
| Fanqie Novel (番茄小说) `fanqie` | CN | 245 million monthly active users (September 2025, more than a year old) and about 145 million daily (2026, month not given). The article names no data source. | [www.woshipm.com](https://www.woshipm.com/operate/6480718.html) | None found. |
| Jianying (剪映) `jianying` | CN | Not disclosed. QuestMobile's first-half 2026 AI report names it but gives no figure. | [m.thepaper.cn](https://m.thepaper.cn/newsDetail_forward_33582491) | No official server found for Jianying. Community servers exist. CapCut, the international app, has an official ChatGPT plugin and is left out. |
| Jiakao Baodian (驾考宝典) `jiakaobaodian` | CN | Unverified. Searches returned only app store listings. | none | None found. |
| Moji Weather (墨迹天气) `moji-weather` | CN | 160 million monthly active users. Low confidence: press report, undated, no source named (article of 9 October 2026). | [www.ctdsb.net](https://www.ctdsb.net/s522_202610/1629453.html) | None found. |
| CamScanner (扫描全能王) `camscanner` | CN | 199 million monthly active users across the parent company's main consumer products (first half of 2026). Company-wide, app not broken out. | [m.tech.china.com](https://m.tech.china.com/articles/20260821/202608211946407.html) | None for the app. The parent's TextIn OCR service has an MCP server for developers. |
| Duolingo `duolingo` | US | 153.1 million monthly and 64.9 million daily active users (quarter ended 30 September 2026, company filing). | [www.sec.gov](https://www.sec.gov/Archives/edgar/data/0001562088/000162828026069474/q3fy26duolingo9-30x26share.htm) | None found. Community servers exist. |
| YouTube `youtube` | US | Over 2 billion logged-in viewers watch music videos each month (October 2025). YouTube publishes no total figure. Read through a secondary page. | [www.digitalapplied.com](https://www.digitalapplied.com/blog/youtube-statistics-2026-platform-data-points) | Not on Google's list of MCP servers (updated 11 December 2026): [Google](https://docs.cloud.google.com/mcp/supported-products). |
| Kindle `kindle` | US | Not disclosed by Amazon. Only signal found: Similarweb usage rank 148 among US Android apps (12 December 2026). | [www.similarweb.com](https://www.similarweb.com/app/google/com.amazon.kindle/) | None found. |
| Calm `calm` | US | Over 180 million downloads (cumulative, undated press page). Monthly active users not disclosed. | [www.calm.com](https://www.calm.com/blog/press) | None found. |
| Goodreads `goodreads` | US | More than 150 million members (September 2023, the last figure found; read through a Wikipedia mirror). | [www.wikiwand.com](https://www.wikiwand.com/en/articles/GoodReads) | None found. The public API stopped issuing keys in December 2020. |
| Nike Run Club `nike-run-club` | US | No official figure. Third-party estimate: 69.9 million iOS installs (AppGoblin, 14 December 2026). | [appgoblin.info](https://appgoblin.info/apps/387771637) | None found. |
| Google Photos (Google 相册) `google-photos` | US | More than 1.5 billion people use it each month (May 2025). | [blog.google](https://blog.google/products/photos/google-photos-10-years-tips-tricks/) | Not on Google's list of MCP servers (updated 11 December 2026): [Google](https://docs.cloud.google.com/mcp/supported-products). |
| Grammarly `grammarly` | US | More than 40 million daily users (October 2025). | [www.businesswire.com](https://www.businesswire.com/news/home/20251029236844/en) | No connector found for the writing assistant. Sibling products Superhuman Mail and Superhuman Docs have connectors. |
| Rocket Money `rocket-money` | US | More than 10 million members (undated About page, read December 2026). | [rocketmoney.com](https://rocketmoney.com/about) | None found. |
| NYT Games `nyt-games` | US | Games played over 11.2 billion times in 2025; Wordle 4.2 billion times. No monthly figure is published. | [wtop.com](https://wtop.com/consumer-news/2026/01/this-just-in-from-the-new-york-times-its-first-2-player-game-and-an-evolving-business-model/) | None found. |
| Netflix `netflix` | US | Over 325 million paid members (Q4 2025, the last count disclosed). | [www.axios.com](https://www.axios.com/2026/01/20/netflix-stock-nflx-subscribers-warner-bros) | None found. There is no public API. |
| LinkedIn `linkedin` | US | More than 1.3 billion members (April 2026). Members are registered accounts, not monthly users. | [news.linkedin.com](https://news.linkedin.com/2026/Q3-Earnings-Highlights) | No official connector for a member's own data found. A "LinkedIn Hiring Pro" connector for posting a job is listed in Claude's directory; its publisher was not confirmed. |
| Anki `anki` | US | AnkiDroid: about 4.0 million unique users on Google Play (end of 2025). Desktop Anki and AnkiMobile: unverified. | [forums.ankiweb.net](https://forums.ankiweb.net/t/ankidroid-2025-wrapped/68014) | None found. It is an open-source, local-first project. |
| Google Translate (Google 翻译) `google-translate` | US | Not researched. No usage figure was collected for this app. | none | Not on Google's list of MCP servers (updated 11 December 2026): [Google](https://docs.cloud.google.com/mcp/supported-products). Third-party wrappers of the translation API exist. |
| Google News (Google 新闻) `google-news` | US | Unverified. No user count found. | none | Not on Google's list of MCP servers (updated 11 December 2026): [Google](https://docs.cloud.google.com/mcp/supported-products). |

Region: CN means an app from China. US means an app from the United States, most of them used worldwide.

## What was left out, and why

These tables are generated from `catalog/_excluded.json`. `anyapp.py find <name>` gives the same reason when it meets one of these apps.

### The value is in the network, so there is nothing to rebuild

| App | Why | Evidence | What the agent can still do |
|---|---|---|---|
| WeChat (微信) | The value is the people, groups, official accounts and mini programs that live inside WeChat. None of that exists outside it, so there is no loop to rebuild. | general knowledge, not searched | Nothing is rebuilt; the agent can draft a message for the person to send, or summarise an export or screenshots the person provides. |
| WhatsApp | The value is the person's contacts and chats. An agent cannot stand in for the people on the other end. | general knowledge, not searched | Nothing is rebuilt; the agent can draft a reply for the person to send, or summarise a chat export the person provides. |
| Douyin (抖音) | The feed is other people's videos, live streams and shops. An agent cannot make that feed. No official MCP was found; community servers exist. | [www.digitaling.com](https://www.digitaling.com/articles/1643879.html) | Nothing is rebuilt; for making your own short videos see the jianying blueprint, and for learning from video see bilibili and youtube. |
| TikTok | The feed is other people's videos. The only official connector found is TikTok for Business, which manages ad campaigns, not the consumer app. | Claude connector directory, looked up 2026-12-15 | Nothing is rebuilt; advertisers can use the official TikTok for Business connector, and the youtube blueprint covers learning from a video you choose. |
| Meituan (美团) | The value is live inventory: restaurants, riders, group deals and rooms held by the service. No official MCP was found. | [eu.36kr.com](https://eu.36kr.com/zh/p/4053377095390343) | Nothing is rebuilt; the agent can plan the week's meals (see xiachufang) or compare options the person pastes in, and the person places the order. |
| Taobao (淘宝) | The value is a marketplace of sellers, live stock and payment. The official MCP servers opened in August 2026 are for merchants and service providers, not shoppers. | [news.qq.com](https://news.qq.com/rain/a/20260805A08ROK00) | Nothing is rebuilt; the agent can write a buying guide from public sources (see xiaohongshu), and the person shops and pays. |
| Uber | The value is live inventory: drivers and cars near you, and a payment at the end. | general knowledge, not searched | Nothing is rebuilt; the agent can work out when to leave and what to tell the driver, and the person requests the ride. |
| DiDi (滴滴出行) | The value is live inventory: drivers and cars near you, and a payment at the end. | general knowledge, not searched | Nothing is rebuilt; the agent can work out when to leave and what to tell the driver, and the person requests the ride. |
| Instagram | The value is the people you follow and who follow you. An agent cannot rebuild a social graph. | general knowledge, not searched | Nothing is rebuilt; the agent can draft captions for the person to post, or turn the person's own photos into an album (see google-photos). |
| Tinder | The value is other people being there, and they expect to be talking to a person. | general knowledge, not searched | Nothing is rebuilt, and the agent does not chat as the person; it can suggest wording that the person sends in their own name. |
| Alipay (支付宝) | The value is moving money, and an agent must not rebuild payment rails. Alipay's official payment MCP is merchant-side: it lets a developer or merchant create, query and refund payments, and it does not reach a consumer's wallet. | [m.jiemian.com](https://m.jiemian.com/article/12614334.html) | Nothing is rebuilt; merchants can use the official payment MCP, and the agent can review a bill export the person provides (see rocket-money). |
| Reddit | The value is the community: people posting, voting and answering. No official consumer MCP was found as of December 2026. | [cryptobriefing.com](https://cryptobriefing.com/reddit-mcp-server-ai-agents-ads/) | Nothing is rebuilt; for one researched answer that maps where people disagree, see the zhihu blueprint. |

### An official connector already exists, so use it

| App | What the vendor offers | Evidence | What to do |
|---|---|---|---|
| Amap (高德地图) | Amap publishes an official MCP server with geocoding, routing, place search and weather. It needs a developer key and serves map data, not your saved places. | [lbs.amap.com](https://lbs.amap.com/api/mcp-server/summary) | Connect the official Amap MCP server and let the agent plan routes with it. |
| Baidu Maps (百度地图) | Baidu Maps publishes an official MCP server. It needs a developer key and serves map data, not user data. | [github.com](https://github.com/baidu-maps/mcp) | Connect the official Baidu Maps MCP server. |
| WPS Office (WPS) | The WPS Open Platform documents an official MCP server. Whether it covers personal accounts or only WPS 365 could not be read. | [open.wps.cn](https://open.wps.cn/documents/app-integration-dev/mcp-server/use-guide.html) | Use the official WPS MCP server; documents are also ordinary files that any agent can read and write. |
| Feishu (飞书) | Lark publishes an official OpenAPI MCP server, plus an official CLI and an OpenClaw plugin. It is a work tool: the data belongs to the tenant and needs admin consent. | [open.larksuite.com](https://open.larksuite.com/document/uAjLw4CM/ukTMukTMukTM/mcp_integration/mcp_installation.md) | Connect the official Feishu / Lark MCP server. |
| DingTalk (钉钉) | DingTalk publishes an official MCP server for contacts, calendar, to-dos, robot messages and check-in, plus an official CLI. | [github.com](https://github.com/open-dingtalk/dingtalk-mcp) | Connect the official DingTalk MCP server. |
| Tonghuashun (同花顺) | Tonghuashun launched the official iFinD MCP in March 2026 with market, fund, macro and filing data. It needs an iFinD terminal key, so it is the professional data terminal and not the consumer app account. An agent must never trade. | [stock.10jqka.com.cn](https://stock.10jqka.com.cn/20260312/c675239015.shtml) | Use the official iFinD MCP for data; placing or changing a trade stays with the person. |
| Meitu (美图秀秀) | Listed as official by a directory; not confirmed on Meitu's own site. The listing describes image generation, retouching, background removal and image-to-video tools from Meitu's AI open platform. | [a2a-mcp.org](https://a2a-mcp.org/entry/meitu-mcp-zh) | Check Meitu's AI open platform for the MCP service before building anything; if it is not there, a studio blueprint is the right shape. |
| Spotify | Spotify launched an official Claude connector on 23 April 2026 for search, playlists, library and playback. | [newsroom.spotify.com](https://newsroom.spotify.com/2026-04-23/claude-integration/) | Connect the official Spotify connector. |
| Audible | Audible has an official Claude connector. It is narrow: one tool for recommendations and previews, with no access to your library, position or notes. | [9to5google.com](https://9to5google.com/2026/04/24/claude-connectors-spotify-uber-turbotax-more/) | Use the official connector for recommendations; for audio made for you, see the ximalaya and dedao blueprints. |
| Strava | Strava runs an official remote MCP server. It is read-only and for subscribers. | [support.strava.com](https://support.strava.com/en-us/articles/15401531-strava-mcp-connector) | Connect the official Strava MCP; without a subscription, the keep and nike-run-club blueprints work from what you report. |
| MyFitnessPal | MyFitnessPal has an official app inside ChatGPT (announced January 2026). No connector for other hosts was found. | [thehealthcaretechnologyreport.com](https://thehealthcaretechnologyreport.com/myfitnesspal-integrates-nutrition-app-into-new-chatgpt-health-experience/) | Use the official ChatGPT app where you have it; elsewhere a ledger blueprint over your own CSV export is the right shape. |
| YNAB | YNAB runs an official MCP endpoint; you choose read-only or read and write when you authorize it. | [support.ynab.com](https://support.ynab.com/en_us/mcp-S1wvNaXAMe.md) | Connect the official YNAB MCP. |
| Tripadvisor | Tripadvisor has an official Claude connector for hotel search and comparison. It covers the public catalogue, not your trips or saves. | [9to5google.com](https://9to5google.com/2026/04/24/claude-connectors-spotify-uber-turbotax-more/) | Use the official connector for hotels; for a one-person travel guide see the xiaohongshu blueprint. |
| Quizlet | Quizlet has an official connector that generates flashcards, and a native ChatGPT app. | Claude connector directory, looked up 2026-12-15 | Use the official Quizlet connector; for spaced review of your own material see the anki blueprint. |
| Coursera | Coursera has an official connector for searching courses and videos and reading course material. | Claude connector directory, looked up 2026-12-15 | Connect the official Coursera connector. |
| Khan Academy | Khan Academy has an official app in ChatGPT with its math question bank for teachers (February 2026). No connector for other hosts was found. | [blog.khanacademy.org](https://blog.khanacademy.org/from-chat-to-classroom-explore-khan-academys-math-questions-in-chatgpt/) | Use the official ChatGPT app where you have it; for a step-by-step tutor with a mistake book see the zuoyebang blueprint. |
| Canva | Canva has an official connector for searching, reading, importing, exporting and autofilling designs. | Claude connector directory, looked up 2026-12-15 | Connect the official Canva connector. |
| Notion | Notion runs an official hosted MCP server. | Claude connector directory, looked up 2026-12-15 | Connect the official Notion MCP. |
| Gmail | Google publishes an official Gmail MCP server as part of Google Workspace. | [developers.google.com](https://developers.google.com/workspace/guides/configure-mcp-servers?hl=en) | Connect the official Gmail MCP. |
| Google Maps | Google publishes an official MCP server, Maps Grounding Lite, for place search, routes and weather. It needs an API key and does not expose your saved lists or history. | [developers.google.com](https://developers.google.com/maps/ai/grounding-lite/reference/mcp) | Connect the official Google Maps MCP. |
| Pinterest | Pinterest announced an official MCP server in September 2026. Its stated scope is data and ads; whether it exposes a person's boards is not confirmed. | [community.pinterest.biz](https://community.pinterest.biz/t/introducing-the-pinterest-mcp-server/51358.md) | Use the official Pinterest MCP for business data; a personal board is still made by hand in the app. |
| AllTrails | AllTrails has an official Claude connector for finding trails and reading trail details. It covers the public catalogue, not your recordings or lists. | [9to5google.com](https://9to5google.com/2026/04/24/claude-connectors-spotify-uber-turbotax-more/) | Connect the official AllTrails connector. |
| AccuWeather | AccuWeather announced an official Claude connector in October 2026 with current, hourly and daily forecasts and alerts. | [corporate.accuweather.com](https://corporate.accuweather.com/newsroom/press-releases/) | Connect the official AccuWeather connector; the moji-weather blueprint turns any forecast into a brief for your own day. |
| Evernote | Evernote offers an official MCP server to all paid users. | [help.evernote.com](https://help.evernote.com/hc/en-us/articles/51596325640339-Evernote-MCP-Model-Context-Protocol) | Connect the official Evernote MCP. |
| Todoist | Todoist lists an official MCP server and integrations with Claude and ChatGPT. | [www.todoist.com](https://www.todoist.com) | Connect the official Todoist MCP. |
| CapCut | CapCut (the international app) ships an official ChatGPT and Codex plugin installed through a skill file. CapCut says it is not an MCP server. No official connector was found for Jianying, the China app, which is why jianying is in the catalog. | [www.capcut.com](https://www.capcut.com/tools/capcut-x-codex) | Use the official CapCut plugin where it is offered; elsewhere the jianying blueprint makes a rough cut with ffmpeg. |
| Adobe Lightroom | Adobe's official creativity connector, launched in April 2026, names Lightroom among its apps. | [blog.adobe.com](https://blog.adobe.com/en/publish/2026/04/28/adobe-for-creativity-connector) | Connect the official Adobe connector. |

## How to re-check an app yourself

1. Search the app's developer site and your host's connector directory for its name.
2. If an official connector exists, add an entry to `_excluded.json` with the source and the date.
3. If none exists, run the fit gate: `python3 scripts/anyapp.py fit --value content|practice|decision|own-files|own-records|people|inventory|payments|device --connector no`.
