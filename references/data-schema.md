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


## `ads_detail` (optional): the "מודעות" tab

```json
"ads_detail": {
  "cfg": {"salesLabel": "מכירות: הקורס שלי", "salesShort": "הקורס"},
  "camps": [{"id": "1202…", "group": "course", "title": "קורס · יוני", "status": "PAUSED", "objective": "OUTCOME_SALES",
             "thumb": "https://…", "url": "https://instagram.com/reel/…", "start": "2026-06-01T10:00:00+03:00", "stop": null,
             "budget": 1500, "budget_kind": "50 ₪ ליום", "spend": 1320.5, "impr": 40210, "reach": 18000, "clicks": 610,
             "lpv": 480, "views": 0, "eng": 900, "purch": 6, "rev": 1782, "leads": 30, "pv": 120, "freq": 2.1}],
  "rows": [{"t": "2026-06-01", "g": "d", "c": "1202…", "spend": 48.2, "impr": 1500, "clicks": 22, "lpv": 18,
            "views": 0, "eng": 30, "purch": 1, "rev": 297, "leads": 2}],
  "creatives": [{"name": "גרפיקה 1", "img": "https://…", "spend": 600, "impr": 18000, "clicks": 300, "lpv": 250,
                 "purch": 4, "rev": 1188, "leads": 12, "views": 0, "pv": 90}],
  "proposals": [{"id": "p1", "kind": "הפעלה מחדש", "title": "…", "why": "…", "goal": "מכירות", "budget": "₪80 ליום · שבוע", "expect": "…", "thumb": ""}]
}
```

`group`: "course" = sales or leads, "live" = followers / engagement / traffic. `g`: "d" daily (t = date) or "h" hourly (t = "YYYY-MM-DDTHH:00", local time). Missing numbers in camps/rows/creatives may be left out (they count as 0 in sums; a section with no data simply does not show). Every number still comes from a tool result in this run.
