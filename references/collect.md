# What to call (MCP Ads, read actions only)

Dispatch pattern: `<category>(action="<name>", params={...})`. If a name fails, `list_actions(category="<category>", search="<word>")` and use the name it returns.

Dates: `CUR_START`..`CUR_END` = last 28 full days; `PREV_START`..`PREV_END` = the 28 days before.

## Instagram (organic_social_action, Instagram login)
- `instagram_login_profile` → username, followers_count, media_count.
- `instagram_login_insights` with `metric="reach,views,accounts_engaged,total_interactions,profile_views,follower_count"`, `period="day"`, `since=CUR_START`, `until=CUR_END` → daily series; repeat for the previous period for totals. Metrics listed under `unavailable` stay null.
- `instagram_login_media` `limit=25` → recent posts (id, caption, media_type, media_product_type, timestamp, like_count, comments_count, permalink, thumbnail/media url).
- For the 10 most recent posts in the current period: `instagram_login_media_insights` → reach, views, saves, shares, total_interactions.
- Format: `media_product_type=REELS` → reel; `CAROUSEL_ALBUM` → carousel; `IMAGE` → image; `VIDEO` → video.

If Instagram is linked through a Facebook Page instead: `meta_ads_instagram_account`, `meta_ads_instagram_media`, `meta_ads_instagram_insights`, `meta_ads_instagram_post_insights` (meta_ads_action).

## Facebook Page (meta_ads_action)
- `meta_ads_pages` → page id, name, followers/fans if given.
- `meta_ads_page_insights` (`page_id`, `start_date`, `end_date`) for both periods → views / reach / engagement series.
- `meta_ads_page_feed` → recent posts; `meta_ads_page_post_insights` for up to 10 of them.

## TikTok (organic_social_action)
- `tiktok_organic_account_stats` → followers, likes, video_count.
- `tiktok_organic_video_stats` `max_count=20` → per video views, likes, comments, shares, create time, share url. Format: video.

## LinkedIn (organic_social_action)
- `linkedin_organic_accounts`. Own profile: `linkedin_organic_my_post_stats` (period totals) and `linkedin_organic_my_followers`. Company page: `linkedin_organic_list_posts`, `linkedin_organic_post_stats`, `linkedin_organic_follower_stats`.

## Threads (organic_social_action)
- `threads_accounts`, `threads_account_insights`, `threads_list_posts`, `threads_post_insights`.

## Meta Ads (meta_ads_action)
- `meta_ads_list_ad_accounts` → account id, currency.
- Campaign level for each period: `meta_ads_insights_report_start` (`level="campaign"`, `since`, `until`, `fields="campaign_name,campaign_id,spend,impressions,clicks,ctr,actions,action_values,purchase_roas"`) then `meta_ads_insights_report_result`. Results = the `actions` entry that matches the campaign goal (lead, onsite_conversion.lead_grouped, purchase, link_click); revenue = matching `action_values` when present.

### Meta Ads: the ads tab (`ads_detail`)
The dashboard has a second tab, "מודעות", built from `ads_detail` (schema in `data-schema.md`). Fill it whenever a Meta ad account is connected and has campaigns in the last 90 days:
- `meta_ads_list_campaigns` (`status_filter="ALL"`) → id, name, status, objective, start_time, stop_time, daily_budget / lifetime_budget (in cents: divide by 100; if empty, read the ad set via `meta_ads_list_adsets`).
- Daily rows: `meta_ads_insights_report_start` with `level="campaign"`, `time_increment="1"`, the last 90 days, `fields="campaign_id,campaign_name,spend,impressions,reach,inline_link_clicks,actions,action_values,frequency,instagram_profile_visits"`, then `meta_ads_insights_report_result` until complete. One row per campaign per day. For a campaign that is live right now you may add hourly rows for the last 2 days (`breakdowns="hourly_stats_aggregated_by_advertiser_time_zone"`, `g:"h"`, convert to local time).
- Creatives: the same report at `level="ad"` without `time_increment` → per ad spend, impressions, clicks, purchases, revenue, leads, video views, profile visits. Merge ads that share a name. Picture: `meta_ads_list_image_assets` (match by file name) or `meta_ads_list_creative_assets` → `thumbnail_url`; when that URL wraps another one in `?url=`, use the inner URL (full size). Leave `img` empty if you cannot find it.
- Mapping from `actions`: purch = `purchase`, rev = `action_values` `purchase`, leads = `lead` or `onsite_conversion.messaging_conversation_started_7d`, lpv = `landing_page_view`, views = `video_view`, eng = `post_engagement`, pv = `instagram_profile_visits`.
- group: `course` for sales / leads campaigns (OUTCOME_SALES, OUTCOME_LEADS, CONVERSIONS), `live` for everything else (engagement, traffic, awareness, profile visits).
- `proposals`: 2–4 next steps Claude suggests from these numbers only (re-run the creative with the best ROAS, boost a post that already beats the median, retarget people who watched). Each one: id, kind, title, why (one sentence with the number), goal, budget, expect. Never claim results you cannot back.
- `cfg.salesLabel` / `cfg.salesShort`: a short name for the sales campaigns (e.g. "מכירות: הקורס שלי" / "הקורס"). Currency is shown in ₪; if the account is not ILS, say so in `notes`.

## Google Ads (google_ads_action)
- `google_ads_list_customers` (or `google_ads_find_account` under an MCC).
- `google_ads_campaign_performance` for each period → per campaign cost, clicks, impressions, conversions, conversion value.

Never call an action whose title or description says WRITE.

## When things are missing (seen in real runs)
- `instagram_login_insights` can fail because Meta has not approved the insights permission. Then leave Instagram `metrics` empty, keep the posts with likes and comments, and say so in `notes`.
- `instagram_login_media` returns only the newest 25. A heavy poster may cover only a few days. Page with the returned cursor until the posts are older than CUR_START, up to about 100 posts.
- A permission error on TikTok (video.list, user.info.stats) means "connected without statistics": add `{"id": "tiktok", "reason": "טיקטוק מחובר בלי הרשאה לסטטיסטיקות. כדאי לחבר אותו מחדש ולאשר את כל ההרשאות"}` to `unavailable`.
- LinkedIn personal profile: `linkedin_organic_my_post_stats` may answer "member analytics are not enabled" with `do_not_retry`. Do not retry or send a reconnect link; add linkedin to `unavailable` ("לינקדאין עוד לא משתף סטטיסטיקות של פרופיל אישי"). A company page has its own connection and does work.
- Any tool answer with `do_not_retry: true`: stop calling that action in this run.
- If an ad account returns 0 rows for the period, leave it out of `ads` and write "בחשבון המודעות לא היו קמפיינים פעילים בתקופה" in `notes`.
- Facebook Page: `meta_ads_page_insights` returns daily `page_media_view` (views), `page_post_engagements` (interactions), `page_views_total` (profile views) and `page_follows` (followers, the last value). Sum the daily values for each period.

## More ad platforms (read actions)
- TikTok Ads (tiktok_ads_action): `tiktok_ads_campaign_report` (`advertiser_id`, `start_date`, `end_date`) for each period → spend, impressions, clicks, conversion. Find the advertiser id with `list_actions(category="tiktok_ads_action", search="advertiser")`.
- LinkedIn Ads (linkedin_ads_action): `linkedin_ads_campaign_report` (`linkedin_account_id`, dates, `time_granularity="ALL"`); the account id via `list_actions(..., search="accounts")`.
- ChatGPT Ads (openai_ads_action): `openai_ads_insights` with `level="account"`, `aggregation_level="campaign"`, `time_granularity="none"` → impressions, clicks, spend per campaign. It takes no date range: say in `notes` which window it returned.
- Microsoft / X / Snapchat: search `list_actions` in the matching category (`bing`, `x_ads_action`) for a READ report action. If there is none (Snapchat has none today), put the platform in `not_connected` and write in `notes` that MCP Ads does not read its data yet.

## YouTube (youtube_action)
- `youtube_channel_analytics` `breakdown="total"` for each period → views, watch time, subscribers gained; `breakdown="day"` for the daily series; `breakdown="video"` `max_results=25` for posts (format: video).

## Website
- GA4 (ga4_action): `ga4_list_properties` if needed, `ga4_overview` (`property_id`, dates) for both periods → sessions, users, pageviews; a top-pages action via `list_actions(category="ga4_action", search="pages")`; conversions via `search="conversions"`.
- Search Console (gsc_action): `gsc_list_sites`, then `gsc_search_analytics` `dimensions="date"` for totals per period (sum clicks and impressions; ctr = clicks / impressions × 100; position = average) and `dimensions="query"` `row_limit=8` for the top queries.
- WordPress (wordpress_action): count posts published in the period (search `list_actions` for "posts"); WooCommerce: `woo_get_sales_report` (`date_min`, `date_max`) for both periods → orders, revenue.
