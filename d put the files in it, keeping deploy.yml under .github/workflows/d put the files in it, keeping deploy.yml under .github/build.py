#!/usr/bin/env python3
"""Generates dist/index.html from apps.json. Standard library only.
Each app needs only a Play Store and/or App Store link. Optional overrides per app:
"name", "icon", "description", "role" (any field you add replaces the fetched one)."""
import html, json, re, urllib.parse, urllib.request
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/120 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")

def meta(page, prop):
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(prop), page)
    return html.unescape(m.group(1)) if m else ""

def from_play(url):
    pkg = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("id", [""])[0]
    page = get(f"https://play.google.com/store/apps/details?id={pkg}&hl=en&gl=us")
    title = re.sub(r"\s+-\s+Apps on Google Play$", "", meta(page, "og:title"))
    return {"name": title, "icon": meta(page, "og:image"),
            "description": meta(page, "og:description")}

def from_appstore(url):
    m = re.search(r"id(\d+)", url)
    cc = re.search(r"apps\.apple\.com/([a-z]{2})/", url)
    data = json.loads(get(f"https://itunes.apple.com/lookup?id={m.group(1)}&country={cc.group(1) if cc else 'us'}"))
    if not data.get("results"):
        return {}
    a = data["results"][0]
    desc = a.get("description", "").strip().split("\n")[0]
    return {"name": a.get("trackName", ""), "icon": a.get("artworkUrl512", ""),
            "description": desc, "rating": a.get("averageUserRating")}

def collect(entry):
    info = {}
    for key, fn in (("appstore", from_appstore), ("play", from_play)):
        if entry.get(key):
            try:
                for k, v in fn(entry[key]).items():
                    info.setdefault(k, v)   # first source wins, fill gaps from the other
            except Exception as e:
                print(f"WARN {key} {entry[key]}: {e}")
    info.update({k: v for k, v in entry.items() if k not in ("play", "appstore")})
    info["play"], info["appstore"] = entry.get("play"), entry.get("appstore")
    return info

def card(a):
    e = html.escape
    desc = a.get("description", "")
    if len(desc) > 180:
        desc = desc[:177].rsplit(" ", 1)[0] + "…"
    btns = ""
    if a.get("play"):
        btns += f'<a class="btn" href="{e(a["play"])}" target="_blank" rel="noopener">Google Play</a>'
    if a.get("appstore"):
        btns += f'<a class="btn" href="{e(a["appstore"])}" target="_blank" rel="noopener">App Store</a>'
    icon = f'<img src="{e(a["icon"])}" alt="" loading="lazy">' if a.get("icon") else ""
    role = f'<p class="role">{e(a["role"])}</p>' if a.get("role") else ""
    return f'<article class="card">{icon}<h3>{e(a.get("name","App"))}</h3>{role}<p>{e(desc)}</p><div class="btns">{btns}</div></article>'

def main():
    cfg = json.loads(Path("apps.json").read_text(encoding="utf-8"))
    p = cfg["profile"]
    cards = "\n".join(card(collect(x)) for x in cfg["apps"])
    links = " · ".join(
        f'<a href="{html.escape(u)}">{n}</a>' for n, u in
        (("GitHub", p.get("github")), ("LinkedIn", p.get("linkedin")),
         ("Email", f'mailto:{p["email"]}' if p.get("email") else None)) if u)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(p["name"])} – Portfolio</title>
<meta name="description" content="{html.escape(p["bio"])}">
<style>
:root{{--bg:#fff;--fg:#14171a;--mut:#5b6670;--card:#f4f6f8;--acc:#2563eb}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f1216;--fg:#e8ecf0;--mut:#9aa5b1;--card:#181d23;--acc:#60a5fa}}}}
*{{box-sizing:border-box}}body{{margin:0;font:16px/1.6 system-ui,sans-serif;background:var(--bg);color:var(--fg)}}
main{{max-width:960px;margin:0 auto;padding:56px 20px}}
h1{{margin:0;font-size:2.2rem}}.sub{{color:var(--mut);margin:.3rem 0 1rem}}
a{{color:var(--acc)}}
.grid{{display:grid;gap:20px;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));margin-top:40px}}
.card{{background:var(--card);border-radius:16px;padding:20px}}
.card img{{width:72px;height:72px;border-radius:16px}}
.card h3{{margin:.8rem 0 .2rem}}.card p{{color:var(--mut);margin:.3rem 0;font-size:.95rem}}
.role{{font-weight:600;color:var(--fg)!important}}
.btns{{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}}
.btn{{text-decoration:none;background:var(--acc);color:#fff;padding:6px 14px;border-radius:999px;font-size:.85rem}}
</style></head><body><main>
<h1>{html.escape(p["name"])}</h1><p class="sub">{html.escape(p["title"])}</p>
<p>{html.escape(p["bio"])}</p><p>{links}</p>
<section class="grid">{cards}</section></main></body></html>"""
    out = Path("dist"); out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    print("Built dist/index.html")

if __name__ == "__main__":
    main()
