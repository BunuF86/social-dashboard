#!/usr/bin/env python3
"""Validate dashboard.json, compute totals and changes, fill the template, open the result.

Usage: python3 build_dashboard.py dashboard.json [-o dashboard.html] [--no-open]
"""
import argparse, base64, json, os, platform, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / 'assets' / 'template.html'
ADS_TEMPLATE = HERE.parent / 'assets' / 'ads_template.html'
NETS = {'instagram', 'facebook', 'tiktok', 'linkedin', 'threads', 'youtube'}
ADS = {'meta', 'google', 'tiktok_ads', 'linkedin_ads', 'openai', 'microsoft', 'x', 'snapchat'}
SITES = {'ga4', 'gsc', 'wordpress', 'woocommerce'}
FORMATS = {'reel', 'video', 'carousel', 'image', 'text'}
CONNECTABLE = NETS | ADS | SITES

WINDOW_TITLE_TAIL = 'דשבורד סושיאל ומודעות'

APP_FLAGS = ["--new-window", "--start-maximized", "--no-first-run", "--no-default-browser-check",
             "--autoplay-policy=no-user-gesture-required"]


def as_address(target):
    """A local file becomes a file:// address; the questionnaire's own local address is used as it is."""
    return str(target) if str(target).startswith("http://127.0.0.1:") else Path(target).as_uri()


def _profile_dir():
    """A browser profile of our own: a separate process, so the window and autoplay flags really apply."""
    root = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".cache")
    path = os.path.join(root, "social-dashboard", "browser")
    os.makedirs(path, exist_ok=True)
    return path


def _mac_app_window(path):
    for app in ("Google Chrome", "Microsoft Edge"):
        if os.path.isdir(f"/Applications/{app}.app"):
            subprocess.run(["open", "-na", app, "--args", *APP_FLAGS, "--user-data-dir=" + _profile_dir(),
                            "--app=" + as_address(path)], check=True, timeout=15)
            return True
    return False


def _windows_app_window(path):
    """Windows: open the report in its own Chrome/Edge window and pull it to the front.

    A plain "open file" only adds a tab to a browser that may sit behind other windows,
    so the user never sees the report arrive.
    """
    roots = [os.environ.get(v) for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    exes = [os.path.join(r, *parts) for parts in (("Google", "Chrome", "Application", "chrome.exe"),
                                                  ("Microsoft", "Edge", "Application", "msedge.exe"))
            for r in roots if r]
    exe = next((e for e in exes if os.path.isfile(e)), None)
    if not exe:
        return False
    subprocess.Popen([exe, *APP_FLAGS, "--user-data-dir=" + _profile_dir(), "--app=" + as_address(path)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Windows refuses focus changes from background processes; a synthetic Alt press lifts that lock.
    script = ("Start-Sleep -Milliseconds 1200; $w = New-Object -ComObject WScript.Shell; "
              "$w.SendKeys('%'); $null = $w.AppActivate('" + WINDOW_TITLE_TAIL + "')")
    try:
        encoded = base64.b64encode(script.encode("utf-16-le")).decode()
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", encoded],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass  # the window is open even if it could not be raised
    return True


def open_in_browser(path):
    """Put the finished report on the user's screen. Returns True only if a launcher was started."""
    is_url = str(path).startswith("http://127.0.0.1:")
    path = str(path) if is_url else str(Path(path).resolve())
    try:
        if sys.platform.startswith("win"):
            if _windows_app_window(path):
                return True
            os.startfile(path)  # noqa: S606 - opening the user's own report
            return True
        if sys.platform == "darwin":
            if _mac_app_window(path):
                return True
            subprocess.run(["open", path], check=True, timeout=15)  # `open` also activates the browser
            return True
        if "microsoft" in platform.release().lower():  # WSL: hand the file to Windows
            win = path if is_url else subprocess.run(["wslpath", "-w", path], capture_output=True, text=True, timeout=10).stdout.strip()
            if win and shutil.which("explorer.exe"):
                subprocess.Popen(["explorer.exe", win])
                return True
        if shutil.which("xdg-open") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    except Exception:
        pass
    return False


def utf8_console():
    # Windows consoles default to a legacy code page and crash or garble Hebrew output.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass



def fail(msg):
    print('REJECTED: ' + msg)
    sys.exit(2)


def num(v, where, allow_none=True):
    if v is None and allow_none:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
        fail(f'{where}: expected a non-negative number or null, got {v!r}')
    return v


def pair(v, where):
    if v is None:
        return None
    if not (isinstance(v, list) and len(v) == 2):
        fail(f'{where}: expected [current, previous]')
    return [num(v[0], where + '[0]'), num(v[1], where + '[1]')]


def change(p):
    if not p or p[0] is None or p[1] in (None, 0):
        return None
    return round((p[0] - p[1]) / p[1] * 100, 1)


def interactions(post):
    vals = [post.get(k) for k in ('likes', 'comments', 'shares', 'saves')]
    vals = [v for v in vals if v is not None]
    return sum(vals) if vals else None


KEYS = ('spend', 'impr', 'clicks', 'lpv', 'views', 'eng', 'purch', 'rev', 'leads')


def build_ads(x, d):
    """The ads tab: same dashboard Benny shows in the webinar, filled with this person's campaigns."""
    if not x:
        return None
    camps = x.get('camps') or []
    if not camps:
        fail('ads_detail.camps is empty: leave ads_detail out instead')
    ids = set()
    for i, c in enumerate(camps):
        w = f'ads_detail.camps[{i}]'
        if not c.get('id') or not c.get('title'):
            fail(f'{w} needs id and title')
        if c.get('group') not in ('course', 'live'):
            fail(f'{w}.group must be "course" (sales / leads) or "live" (followers / engagement / traffic)')
        for k in KEYS + ('reach', 'pv', 'budget'):
            num(c.get(k), f'{w}.{k}')
            c[k] = c.get(k) or 0
        ids.add(c['id'])
    rows = x.get('rows') or []
    for i, r in enumerate(rows):
        w = f'ads_detail.rows[{i}]'
        if r.get('c') not in ids:
            fail(f'{w}.c must be one of the campaign ids')
        if not isinstance(r.get('t'), str) or len(r['t']) < 10:
            fail(f'{w}.t must be "YYYY-MM-DDTHH:00"')
        if len(r['t']) == 10:
            r['t'] += 'T00:00'
        r['g'] = r.get('g') or 'd'
        for k in KEYS:
            num(r.get(k), f'{w}.{k}')
            r[k] = r.get(k) or 0
    rows.sort(key=lambda r: r['t'])
    crs = []
    for i, c in enumerate(x.get('creatives') or []):
        for k in KEYS + ('pv',):
            num(c.get(k), f'ads_detail.creatives[{i}].{k}')
            c[k] = c.get(k) or 0
        c['video'] = bool(c.get('video') or c.get('views'))
        crs.append(c)
    crs.sort(key=lambda c: (-c['rev'], -c['clicks']))
    data = {'generated': x.get('generated') or (d.get('generated', '') + 'T12:00'), 'rows': rows, 'camps': camps, 'creatives': crs,
            'proposals': x.get('proposals') or [], 'actions': {'refresh': {}, 'decisions': {}, 'creatives': []},
            'cfg': x.get('cfg') or {}}
    if not rows:
        fail('ads_detail.rows is empty: add daily rows per campaign')
    html = ADS_TEMPLATE.read_text(encoding='utf-8')
    return html.replace('/*__DATA__*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))


def shell(social, ads_html, d):
    """One page, two tabs (social / ads), like Benny's control center."""
    import html as H
    tabs = [('social', 'סושיאל', social)] + ([('ads', 'מודעות', ads_html)] if ads_html else [])
    btn = ''.join(f'<button data-t="{k}" class="{"on" if i == 0 else ""} {"ads" if k == "ads" else ""}">{n}</button>' for i, (k, n, _) in enumerate(tabs))
    frames = ''.join(f'<iframe data-t="{k}" class="{"on" if i == 0 else ""}" srcdoc="{H.escape(body, quote=True)}" title="{n}"></iframe>' for i, (k, n, body) in enumerate(tabs))
    owner = H.escape(str(d.get('owner') or ''))
    return f"""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>מרכז השליטה · {owner}</title><style>
*{{box-sizing:border-box}}html,body{{margin:0;height:100%;background:#f6f9fc;font:15px Heebo,Rubik,system-ui,sans-serif}}
.nav{{position:fixed;z-index:5;display:flex;gap:6px;background:#16161A;padding:8px;border-radius:22px;left:50%;bottom:14px;transform:translateX(-50%);box-shadow:0 14px 34px -12px rgba(0,0,0,.5)}}
.nav b{{display:none;color:#fff;font-size:19px;padding:0 12px 20px}}
.nav button{{border:0;background:none;color:#B9B8C2;font-family:inherit;font-size:15px;font-weight:700;padding:11px 22px;border-radius:15px;cursor:pointer}}
.nav button.on{{background:#fff;color:#16161A}}
.nav button.ads{{background:linear-gradient(135deg,#FFD84D,#FFB21E);color:#2A1E00}}
.nav button.ads.on{{outline:2px solid #fff}}
iframe{{display:none;border:0;width:100%;height:100vh}}iframe.on{{display:block}}
@media(min-width:1024px){{body{{padding-right:220px}}.nav{{flex-direction:column;top:0;bottom:0;right:0;left:auto;transform:none;width:220px;border-radius:0;padding:26px 14px;justify-content:flex-start}}.nav b{{display:block}}.nav button{{text-align:right}}}}
</style></head><body><nav class="nav"><b>מרכז השליטה</b>{btn}</nav>{frames}
<script>document.querySelectorAll('.nav button').forEach(b=>b.onclick=()=>{{document.querySelectorAll('[data-t]').forEach(e=>e.classList.toggle('on',e.dataset.t===b.dataset.t))}})</script></body></html>"""


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('-o', '--out', default='dashboard.html')
    ap.add_argument('--no-open', action='store_true')
    a = ap.parse_args()
    try:
        d = json.loads(Path(a.data).read_text(encoding='utf-8'))
    except Exception as e:
        fail(f'cannot read JSON: {e}')

    per = d.get('period') or {}
    if not (isinstance(per.get('current'), list) and len(per['current']) == 2):
        fail('period.current must be [start, end]')

    nets = d.get('networks') or []
    ads = d.get('ads') or []
    sites = d.get('sites') or []
    if not nets and not ads and not sites:
        fail('no connected network, ad account or site: nothing to show')
    for i, x in enumerate(sites):
        w = f'sites[{i}]'
        if x.get('source') not in SITES:
            fail(f'{w}.source must be one of {sorted(SITES)}')
        x['metrics'] = {k: pair(v, f'{w}.metrics.{k}') for k, v in (x.get('metrics') or {}).items()}
        x['changes'] = {k: change(v) for k, v in x['metrics'].items()}
        for j, r in enumerate(((x.get('top') or {}).get('rows')) or []):
            if not (isinstance(r, list) and len(r) == 2):
                fail(f'{w}.top.rows[{j}] must be [label, value]')
            num(r[1], f'{w}.top.rows[{j}][1]')
    d['sites'] = sites

    seen = set()
    all_posts = []
    for i, n in enumerate(nets):
        w = f'networks[{i}]'
        if n.get('id') not in NETS:
            fail(f'{w}.id must be one of {sorted(NETS)}')
        if n['id'] in seen:
            fail(f'{w}: {n["id"]} appears twice; merge it into one entry')
        seen.add(n['id'])
        num(n.get('followers'), w + '.followers')
        m = n.get('metrics') or {}
        n['metrics'] = {k: pair(v, f'{w}.metrics.{k}') for k, v in m.items()}
        n['changes'] = {k: change(v) for k, v in n['metrics'].items()}
        daily = n.get('daily')
        if daily:
            pts = daily.get('points') or []
            for j, p in enumerate(pts):
                if not (isinstance(p, list) and len(p) == 2):
                    fail(f'{w}.daily.points[{j}] must be [date, value]')
                num(p[1], f'{w}.daily.points[{j}]')
        for j, p in enumerate(n.get('posts') or []):
            pw = f'{w}.posts[{j}]'
            if p.get('format') not in FORMATS:
                fail(f'{pw}.format must be one of {sorted(FORMATS)}')
            for k in ('views', 'reach', 'likes', 'comments', 'shares', 'saves'):
                num(p.get(k), f'{pw}.{k}')
            p['caption'] = (p.get('caption') or '')[:120]
            p['interactions'] = interactions(p)
            p['network'] = n['id']
            all_posts.append(p)

    for i, ad in enumerate(ads):
        w = f'ads[{i}]'
        if ad.get('platform') not in ADS:
            fail(f'{w}.platform must be one of {sorted(ADS)}')
        t = ad.get('totals') or {}
        ad['totals'] = {k: pair(v, f'{w}.totals.{k}') for k, v in t.items()}
        ad['changes'] = {k: change(v) for k, v in ad['totals'].items()}
        sp, rs, rv = ad['totals'].get('spend'), ad['totals'].get('results'), ad['totals'].get('revenue')
        ad['cpr'] = [round(sp[k] / rs[k], 2) if sp and rs and sp[k] is not None and rs[k] else None for k in (0, 1)] if sp and rs else None
        ad['roas'] = [round(rv[k] / sp[k], 2) if rv and sp and rv[k] is not None and sp[k] else None for k in (0, 1)] if rv and sp else None
        ad['changes']['cpr'] = change(ad['cpr'])
        for j, c in enumerate(ad.get('campaigns') or []):
            cw = f'{w}.campaigns[{j}]'
            for k in ('spend', 'results', 'clicks', 'impressions', 'revenue'):
                num(c.get(k), f'{cw}.{k}')
            c['cpr'] = round(c['spend'] / c['results'], 2) if c.get('spend') is not None and c.get('results') else None
            c['roas'] = round(c['revenue'] / c['spend'], 2) if c.get('revenue') is not None and c.get('spend') else None

    un = [u for u in (d.get('unavailable') or []) if isinstance(u, dict) and u.get('id') in CONNECTABLE]
    d['unavailable'] = [{'id': u['id'], 'reason': str(u.get('reason') or '')[:160]} for u in un]
    nc = [x for x in (d.get('not_connected') or []) if x in CONNECTABLE and x not in {u['id'] for u in un}]
    connected = seen | {ad['platform'] for ad in ads} | {x['source'] for x in sites}
    d['not_connected'] = [x for x in nc if x not in connected]

    # headline numbers across networks
    def total(key):
        cur = [n['metrics'][key][0] for n in nets if n['metrics'].get(key) and n['metrics'][key][0] is not None]
        prev = [n['metrics'][key][1] for n in nets if n['metrics'].get(key) and n['metrics'][key][1] is not None]
        return [sum(cur) if cur else None, sum(prev) if len(prev) == len(cur) and prev else None]
    fol = [n.get('followers') for n in nets if n.get('followers') is not None]
    d['headline'] = {
        'followers': sum(fol) if fol else None,
        'reach': total('reach'), 'views': total('views'), 'interactions': total('interactions'),
        'posts': sum(1 for p in all_posts if p.get('date') and p['date'] >= per['current'][0]),
    }
    d['headline']['sources'] = {k: [n['id'] for n in nets if n['metrics'].get(k) and n['metrics'][k][0] is not None] for k in ('reach', 'views', 'interactions')}
    for k in ('reach', 'views', 'interactions'):
        d['headline'][k + '_change'] = change(d['headline'][k])

    ranked = [p for p in all_posts if p['interactions'] is not None]
    ranked.sort(key=lambda p: p['interactions'], reverse=True)
    d['top_posts'] = ranked[:6]
    d['weak_posts'] = list(reversed(ranked[-3:])) if len(ranked) > 6 else []
    fmt = {}
    for p in ranked:
        fmt.setdefault(p['format'], []).append(p['interactions'])
    d['formats'] = sorted(([k, round(sum(v) / len(v)), len(v)] for k, v in fmt.items()), key=lambda r: -r[1])

    insights = [s for s in (d.get('insights') or []) if isinstance(s, str) and s.strip()][:5]
    d['insights'] = insights

    social = TEMPLATE.read_text(encoding='utf-8').replace('/*__DATA__*/null', json.dumps(d, ensure_ascii=False).replace('</', '<\\/'))
    ads_html = build_ads(d.get('ads_detail'), d)
    html = shell(social, ads_html, d)
    out = Path(a.out).resolve()
    out.write_text(html, encoding='utf-8')
    if a.no_open:
        print(f'BUILT {out}')
        return
    ok = open_in_browser(out)
    print(('OPENED ' if ok else 'NOT OPENED ') + str(out))


if __name__ == '__main__':
    main()
