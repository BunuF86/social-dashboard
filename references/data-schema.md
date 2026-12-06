# dashboard.json

Unknown values are `null` (never 0, never a guess). Dates `YYYY-MM-DD`. Money as numbers in the account currency.

```json
{
  "owner": "שם או @handle",
  "generated": "2026-12-06",
  "period": {"current": ["2026-11-08", "2026-12-05"], "previous": ["2026-10-11", "2026-11-07"]},
  "networks": [
    {
      "id": "instagram",              // instagram | facebook | tiktok | linkedin | threads | youtube
      "handle": "@name",
      "followers": 22200,
      "metrics": {                   // period totals; each [current, previous] or null
        "reach": [120000, 98000],
        "views": [340000, 300000],
        "interactions": [5400, 4100],
        "profile_views": [2100, 1800]
      },
      "daily": {"metric": "reach", "points": [["2026-11-08", 3900], ["2026-11-09", 4100]]},
      "posts": [
        {"date": "2026-12-01", "format": "reel", "caption": "טקסט קצר", "url": "https://...",
         "thumb": "https://...", "views": 15000, "reach": 12000, "likes": 420, "comments": 31,
         "shares": 12, "saves": 40}
      ]
    }
  ],
  "ads": [
    {
      "platform": "meta",            // meta | google | tiktok_ads | linkedin_ads | openai | microsoft | x | snapchat
      "account": "שם החשבון",
      "currency": "ILS",
      "totals": {"spend": [5200, 4800], "results": [210, 160], "clicks": [3100, 2800],
                 "impressions": [410000, 380000], "revenue": [null, null]},
      "result_label": "לידים",
      "campaigns": [
        {"name": "לידים · וובינר", "status": "ACTIVE", "spend": 1800, "results": 95,
         "clicks": 1200, "impressions": 140000, "revenue": null}
      ]
    }
  ],
  "sites": [
    {
      "source": "ga4",               // ga4 | gsc | wordpress | woocommerce
      "name": "example.co.il",
      "currency": "ILS",             // only for woocommerce revenue
      "metrics": {"sessions": [8200, 7600], "users": [6100, 5900], "conversions": [140, 120]},
      "top": {"label": "הדפים הנצפים ביותר", "rows": [["/", 3100], ["/blog/ai", 900]]}
    }
  ],
  "unavailable": [{"id": "linkedin", "reason": "לינקדאין עוד לא משתף סטטיסטיקות של פרופיל אישי דרך MCP Ads"}],
  "not_connected": ["linkedin", "threads", "google"],
  "insights": ["משפט אחד שמבוסס על הנתונים", "..."],
  "notes": "איזה חשבון נבחר כשהיו כמה, ומה לא היה זמין"
}
```

`format`: reel | video | carousel | image | text. `interactions` = likes + comments + shares + saves when the platform does not give a total.

Site metric keys: ga4 → sessions, users, new_users, pageviews, conversions. gsc → clicks, impressions, ctr (percent), position. wordpress → posts, comments, form_entries. woocommerce → orders, revenue, avg_order. Any key in `not_connected` must be a network id, an ads platform or a site source.

`unavailable` = connected, but the platform refused the statistics (permission not approved yet, missing scope). One short Hebrew reason, no technical words. It shows as a muted card, not as a connect card.
