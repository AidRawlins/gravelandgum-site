#!/usr/bin/env python3
"""Place pages, sitemap.xml and robots.txt for gravelandgum.com (IT, 31 Dec 2026).

Aid's 39A and 43B: one page per place, wording approved by Aid (HO-MKT-IT-024 and 026).
A page is only written when its slug is in READY. Marketing asked IT to wait until Gravel
& Gum has confirmed every photo is really from that place, so READY starts empty.
Products and prices come from gallery-feed.json, so a page never carries a typed price.

  python3 tools/build_place_pages.py            write what is READY, and the sitemap
  python3 tools/build_place_pages.py --preview DIR   write all five pages into DIR only
"""
import html
import json
import pathlib
import sys

SITE = "https://gravelandgum.com"
ROOT = pathlib.Path(__file__).resolve().parent.parent
READY = []   # e.g. ["whitsundays", "urunga"] once Gravel & Gum confirms the photos

PLACES = {
    "whitsundays": {
        "h1": "Whitsundays Photo Prints and Gifts", "short": "Whitsundays",
        "text": "Turquoise passages, green islands and big summer clouds, photographed from lookouts in the Whitsundays, Queensland. Take the view home as a print, a mug or a coaster.",
        "desc": "Original Whitsundays photos on art prints, canvases, mugs and coasters. Photographed in Queensland by Gravel & Gum.",
        "codes": "0493 0494 0495 0481 0436"},
    "port-douglas": {
        "h1": "Port Douglas Photo Prints and Gifts", "short": "Port Douglas",
        "text": "A white sail between the palms, coconut trees leaning over a calm bay, and a long curve of beach under misty blue ranges. Photographed in Port Douglas, Far North Queensland.",
        "desc": "Original Port Douglas photos on prints, canvases, mugs and coasters: palms, yachts and tropical flowers. By Gravel & Gum.",
        "codes": "0142 0324 0062 0065 0075 0059 0375 0378 0373 0376 0439 0440"},
    "port-macquarie": {
        "h1": "Port Macquarie Photo Prints and Gifts", "short": "Port Macquarie",
        "text": "A small white lighthouse under a mackerel sky, surf around a rocky headland, and a koala asleep in the fork of a gum tree. Photographed in Port Macquarie, NSW.",
        "desc": "Original Port Macquarie photos on prints, canvases, mugs and phone cases: the lighthouse, the surf and the koalas. By Gravel & Gum.",
        "codes": "0517 0516 0515 0533 0524 0526 0532 0518 0531 0514"},
    "urunga": {
        "h1": "Urunga Photo Prints and Gifts", "short": "Urunga",
        "text": "A long timber jetty footbridge mirrored in still water, under a pink and gold sunset. Photographed in Urunga, on the Mid North Coast of NSW.",
        "desc": "Urunga at sunset on art prints, canvases, mugs, coasters and phone cases. Original photos by Gravel & Gum.",
        "codes": "0510 0511"},
    "sydney-harbour": {
        "h1": "Sydney Harbour Photo Prints and Gifts", "short": "Sydney Harbour",
        "text": "The harbour bridge in silhouette against a golden sunset, and purple jacarandas in full bloom above the blue water. Photographed at Sydney Harbour, NSW.",
        "desc": "Sydney Harbour sunset and jacaranda photos on art prints, canvases, mugs and coasters. Original photos by Gravel & Gum.",
        "codes": "0525 0483"},
}

CSS = """:root{--gum:#2F4F3E;--dirt:#B5542A;--bone:#F3EFE6;--bitumen:#1F1F1C;--gum-deep:#22392C}
*{box-sizing:border-box}body{margin:0;background:var(--gum);color:var(--bone);font:400 17px/1.65 "Source Sans 3",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1040px;margin:0 auto;padding:0 24px}h1,h2{font-family:"Barlow Condensed",sans-serif;font-weight:600;line-height:1.1;margin:0}
a{color:inherit;text-underline-offset:2px}a:focus-visible{outline:2px solid var(--bone);outline-offset:3px}
header.site{padding:24px 0;border-bottom:1px solid rgba(243,239,230,.16)}.wordmark{display:flex;align-items:center;gap:14px;text-decoration:none}
.badge{width:50px;height:50px;flex:0 0 auto;border-radius:50%;overflow:hidden;background:var(--gum-deep)}.badge img{display:block;width:100%;height:100%;object-fit:cover;transform:scale(1.16)}
.wm{font-family:"Barlow Condensed",sans-serif;font-weight:600;font-size:32px;line-height:1;letter-spacing:.055em;white-space:nowrap}.wm span{color:var(--dirt);padding:0 .12em}
main.wrap{padding-top:44px;padding-bottom:56px}h1{font-size:clamp(34px,6vw,50px)}.lede{max-width:60ch;font-size:20px;margin:14px 0 34px;color:rgba(243,239,230,.92)}
.d{display:grid;grid-template-columns:minmax(0,360px) 1fr;gap:26px;padding:28px 0;border-top:1px solid rgba(243,239,230,.16)}
.d img{display:block;width:100%;height:auto;aspect-ratio:1/1;object-fit:contain;background:#fff;border-radius:3px}.d h2{font-size:28px;margin-bottom:12px}.d p{margin:8px 0 14px;color:rgba(243,239,230,.82);max-width:56ch}
.d ul{list-style:none;margin:0;padding:0}.d li{border-top:1px solid rgba(243,239,230,.16)}.d li a{display:flex;justify-content:space-between;gap:14px;padding:11px 0;text-decoration:none;font-weight:600}.d li a:hover{text-decoration:underline}.d li span{font-weight:400;white-space:nowrap}
.more{border-top:1px solid rgba(243,239,230,.16);padding-top:26px;margin-top:8px}footer{padding:28px 0 44px;color:rgba(243,239,230,.7);font-size:14px;border-top:1px solid rgba(243,239,230,.16)}
@media(max-width:680px){.d{grid-template-columns:1fr}}"""

e = html.escape


def money(n):
    return f"From ${n:,.2f}"


def img(url, w):
    return url + ("&" if "?" in url else "?") + f"width={w}"


def page(slug, designs, listed, asset="/"):
    p = PLACES[slug]
    rows, first = [], None
    for c in p["codes"].split():
        d = designs.get("GG" + c)
        if not d or not d.get("products"):
            print(f"  note: GG{c} has nothing on sale, left out of {slug}")
            continue
        first = first or d
        items = "".join(f'<li><a href="{e(x["url"])}">{e(x["title"])}<span>{money(x["from"])}</span></a></li>'
                        for x in d["products"])
        rows.append(f'<article class="d"><img src="{e(img(d["image"], 720))}" alt="{e(d["name"])}" width="720" height="720"'
                    f'{"" if len(rows) == 0 else " loading=lazy"}><div><h2>{e(d["name"])}</h2>'
                    f'<ul>{items}</ul></div></article>')
    others = " · ".join(f'<a href="{asset}places/{s}/">{e(PLACES[s]["short"])}</a>' for s in listed if s != slug)
    url = f"{SITE}/places/{slug}/"
    return f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p["h1"])} | Gravel &amp; Gum</title>
<meta name="description" content="{e(p["desc"])}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{e(p["h1"])}"><meta property="og:description" content="{e(p["desc"])}">
<meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:image" content="{e(img(first["image"], 1200))}">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<header class="site"><div class="wrap"><a class="wordmark" href="{asset}"><span class="badge"><img src="{asset}images/gg-badge-logo.png" alt=""></span><span class="wm">GRAVEL<span>&amp;</span>GUM</span></a></div></header>
<main class="wrap"><h1>{e(p["h1"])}</h1><p class="lede">{e(p["text"])}</p>
{"".join(rows)}
<p class="more"><a href="{asset}#gallery">See every design</a>{" · " + others if others else ""}</p></main>
<footer><div class="wrap">CommsPartner Pty Ltd ATF Rawlins Family Trust trading as Gravel &amp; Gum</div></footer>
</body></html>
"""


def main():
    feed = json.loads((ROOT / "gallery-feed.json").read_text(encoding="utf-8"))
    designs = {d["code"].upper(): d for d in feed["designs"]}
    if "--preview" in sys.argv:
        out = pathlib.Path(sys.argv[sys.argv.index("--preview") + 1])
        for s in PLACES:
            (out / "places" / s).mkdir(parents=True, exist_ok=True)
            (out / "places" / s / "index.html").write_text(page(s, designs, list(PLACES)), encoding="utf-8")
        return
    for s in READY:
        (ROOT / "places" / s).mkdir(parents=True, exist_ok=True)
        (ROOT / "places" / s / "index.html").write_text(page(s, designs, READY), encoding="utf-8")
    urls = [f"{SITE}/"] + [f"{SITE}/places/{s}/" for s in READY]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")


if __name__ == "__main__":
    main()
