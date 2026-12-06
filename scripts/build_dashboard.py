#!/usr/bin/env python3
"""Validate dashboard.json, compute totals and changes, fill the template, open the result.

Usage: python3 build_dashboard.py dashboard.json [-o dashboard.html] [--no-open]
"""
import argparse, base64, json, os, platform, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / 'assets' / 'template.html'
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

    html = TEMPLATE.read_text(encoding='utf-8')
    payload = json.dumps(d, ensure_ascii=False).replace('</', '<\\/')
    html = html.replace('/*__DATA__*/null', payload)
    out = Path(a.out).resolve()
    out.write_text(html, encoding='utf-8')
    if a.no_open:
        print(f'BUILT {out}')
        return
    ok = open_in_browser(out)
    print(('OPENED ' if ok else 'NOT OPENED ') + str(out))


if __name__ == '__main__':
    main()
