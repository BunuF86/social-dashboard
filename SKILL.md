---
name: social-dashboard
description: Build a personal social media and ads dashboard for anyone. Asks in a short, friendly chat which networks they want, sends the connect link for each one through MCP Ads, then pulls the data from the accounts they connected - Instagram, Facebook Page, TikTok, LinkedIn, Threads, Meta Ads and Google Ads - as a designed, interactive HTML report that opens on their screen. Shows the last 28 days against the 28 before: followers, reach, engagement, best and weakest posts, what works by format, ad spend, leads, cost per lead and ROAS, plus short written insights, and a second "מודעות" tab (spend vs revenue, creatives, alerts, proposals to approve) when a Meta ad account is connected. Use for "תבנה לי דשבורד סושיאל", "דשבורד שיווק", "איך הרשתות שלי עובדות", "סיכום סושיאל ומודעות", "social dashboard", "marketing dashboard", "how are my socials doing". Read-only. Respond in Hebrew unless asked otherwise.
---

# דשבורד סושיאל ומודעות · AI פשוט

Build one snapshot dashboard from the person's own connected accounts. It is read-only: never publish, reply, change a budget, pause, or create anything, even if a tool would allow it.

## 0. Is MCP Ads here?

The data comes only from the MCP Ads connector (tools named like `connect_platforms`, `organic_social_action`, `meta_ads_action`, `google_ads_action`, `list_actions`). If those tools are not available, stop and send one short message that fits where you run:
- Claude (app or claude.ai): "הדשבורד עובד דרך MCP Ads, שמחבר את חשבונות הסושיאל והמודעות שלך ל-AI (יש 7 ימי ניסיון חינם). לחצו כאן כדי להוסיף אותו: https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=mcp-ads&connectorUrl=https%3A%2F%2Fmcp-ads.com%2Fmcp-slim , אשרו בחלון שנפתח, פתחו שיחה חדשה וכתבו שוב "תבנה לי דשבורד"."
- Claude Code: offer to run `claude mcp add --transport http mcp-ads https://mcp-ads.com/mcp-slim` for them (ask first), then say: "עכשיו סגרו ופתחו מחדש את Claude Code, וכתבו שוב "תבנה לי דשבורד". בפעם הראשונה ייפתח דפדפן לאישור."
- Codex: offer to add to `~/.codex/config.toml` the lines `[mcp_servers.mcp-ads]` and `url = "https://mcp-ads.com/mcp-slim"` (ask first), then the same restart line.

## 1. A short, easy conversation: what goes into the dashboard

The person may know nothing about connectors, APIs or permissions. Keep every message short, warm, in plain Hebrew, one question at a time, no technical words (no "OAuth", "API", "token", "scope").

1. Call `connect_platforms` (read-only). It returns every platform with `connected` true/false, the connected account names, and a `connect_url` for each one.
2. Ask one question, as a multiple-choice question if the host has a question tool (several answers allowed), otherwise as a short numbered list: "מה תרצה לראות בדשבורד?" Group it in three short lines and mark what is already connected with ✓:
   - רשתות: אינסטגרם · דף פייסבוק · טיקטוק · לינקדאין · Threads · יוטיוב
   - מודעות: Meta (פייסבוק ואינסטגרם) · גוגל · טיקטוק · לינקדאין · ChatGPT · Microsoft (Bing) · Snapchat
   - האתר: Google Analytics · Search Console · WordPress / WooCommerce
   Pre-select what is already connected. If nothing is connected, say it in one friendly line before the question ("עוד לא חיברת כלום, זה לוקח דקה לכל אחד"). If they name something not on the list, check `connect_platforms` for it; if it is not there, say in one line that MCP Ads does not support it yet.
3. For each chosen item that is not connected, send its link from `connect_url` (use the platform key from `connect_platforms`: instagram_login, meta_organic (Facebook Page), tiktok_organic, linkedin_organic, threads, youtube, meta_ads, google_ads, tiktok_ads, linkedin_ads, openai_ads, microsoft_ads, snapchat_ads, ga4, gsc, wordpress). Some platforms (`connect_kind: dashboard`, e.g. WordPress, Snapchat, ChatGPT Ads, Microsoft) connect from the MCP Ads accounts page: send `manage_url` and say "שם לוחצים על הפלטפורמה ומחברים", one line each, plus: "לוחצים, מתחברים עם החשבון הרגיל שלכם ומאשרים. כל קישור עובד פעם אחת ל-30 דקות. כשסיימתם כתבו לי 'חיברתי'."
4. When they answer, call `connect_platforms` again to check. Anything still not connected: offer a fresh link once, or "נמשיך בינתיים בלי זה?". Never block the whole dashboard on one network.
5. If a network has several accounts (two ad accounts, two Pages), ask once which one, as a short choice. If they say "כולם" for ad accounts, include each as its own entry in `ads`.

Then say one line and work quietly: "מעולה, אוסף את הנתונים. זה לוקח דקה או שתיים."

Use the person's answers as the scope: collect only what they chose. Put in `not_connected` only the networks they wanted but did not manage to connect.

## 2. Collect

Period: the last 28 full days (`period.current`) and the 28 days before them (`period.previous`). Today is the day the skill runs.

For each chosen and connected network collect what `references/collect.md` lists: followers now, period totals (reach / views / interactions) for both periods when the tool returns them, a daily series when available, and up to 25 recent posts with their own numbers. For ads: per campaign spend, results (leads or conversions), clicks, impressions, and revenue when the account reports it. For the website: the period totals of each source in `sites` (visits, users, conversions, Google clicks and impressions, orders and revenue), plus one short top list (top pages, top search queries or top products).

Rules:
- Every number must come from a tool result in this run. If a metric is missing, leave it out (null). Never estimate, never fill with 0.
- Keep post captions short (first 120 characters), and keep each post's permalink when given.
- Classify each post's format from the tool data: reel, video, carousel, image, text.

## 3. Write `dashboard.json`

Follow `references/data-schema.md` exactly. Then write 3 to 5 `insights` in plain Hebrew, each one sentence that points at something in the data ("הרילס הביאו פי 2 מעורבות מתמונות", "עלות לליד ירדה ב-18% מול החודש הקודם"). Only claims the numbers in the JSON support. No advice to spend more, no promises.

## 3b. The ads tab

If a Meta ad account is connected and has campaigns, also fill `ads_detail` as `references/collect.md` explains ("Meta Ads: the ads tab"). The dashboard then opens with two tabs, סושיאל and מודעות (spend vs. revenue with a chart you can compare to views, clicks or leads, KPI cards, funnel, live campaigns with budget left and a countdown, creatives ranked by revenue, alerts, Claude's proposals waiting for approval, and tables). Buttons in that tab never act on their own: they copy a request to the clipboard for the person to paste back to you. When they paste one, treat it as a normal request: for anything that spends money or publishes, create it PAUSED and show it before turning it on.

## 4. Build and open

Run: `python3 scripts/build_dashboard.py dashboard.json -o dashboard.html` (on Windows `python` or `py`). The script lives in this skill's folder; write the JSON and the HTML in the person's working folder. It validates the data, computes totals and changes, fills the template and opens the file. If it rejects the data, fix the data, never the script or the template.

The script prints `OPENED <path>` or `NOT OPENED <path>`. Last message, one line: "הדשבורד מוכן ונפתח אצלך על המסך." or, if not opened, "הדשבורד מוכן. פתחו את הקובץ: <path>". Do not repeat the numbers in the chat.

## Boundaries

- If a connected network answers with a permission error, keep going without it, add it to `not_connected`, and in the last message offer its reconnect link from `connect_platforms` in one line.

- Read-only, always.
- Numbers only from this run's tool results. A network that is not connected appears as a "connect" card, not as zeros.
- Do not compare the person to other accounts or promise results.
