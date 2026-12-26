#!/usr/bin/env python3
"""Build gallery-feed.json for gravelandgum.com (IT, 26 Dec 2026, HO-GG-IT-054).

One entry per Gravel & Gum photo design (the gg#### tag), each listing every
ACTIVE product made from that photo. Reads only the Cut Price Gadgets store's
PUBLIC product feed (what any shopper's browser can see): no keys, no secrets,
no writes to the store. Only published (ACTIVE) products appear in that feed,
so hidden drafts never show. Run by .github/workflows/wallart-feed.yml.

Safety: exits with an error (nothing committed) if any page fails, or if the
design count drops by more than half against the file already in the repo.
"""
import html, json, re, sys, time, urllib.request
from collections import defaultdict
from datetime import datetime, timezone

STORE = "https://www.cutpricegadgets.com"
OUT = "gallery-feed.json"
UA = "gravelandgum.com gallery feed (hello@gravelandgum.com)"
DESIGN = re.compile(r"(?i)^gg(\d{4})$")
STATES = {"NSW": "NSW", "New South Wales": "NSW", "VIC": "VIC", "Victoria": "VIC",
          "QLD": "QLD", "Queensland": "QLD", "WA": "WA", "Western Australia": "WA",
          "SA": "SA", "South Australia": "SA", "TAS": "TAS", "Tasmania": "TAS",
          "NT": "NT", "Northern Territory": "NT", "ACT": "ACT"}

# Filter chips (HO-GG-IT-054). Tags first, then words in the title or caption.
CHIPS = [
    ("coast", "Beach & coast", ["gg-coast", "gg-beaches", "gg-island-life"],
     r"beach|coast|bay|headland|ocean|sea\b|shore|reef|rock ?pool|island|inlet|cliff|lighthouse|dune"),
    ("surf", "Surf", [], r"surf|wave|swell|point break"),
    ("wildlife", "Wildlife & birds", ["gg-wildlife", "gg-butterflies", "gg-magpies"],
     r"bird|kangaroo|koala|magpie|pelican|turtle|fish|cassowary|kookaburra|butterfly|lizard|dragon|monitor|peacock|snail|yabby|barracuda|angelfish|wombat|emu|cockatoo|parrot|lorikeet"),
    ("flowers", "Flowers & plants", ["gg-flowers"],
     r"flower|lily|lilies|lotus|hibiscus|grevillea|bottlebrush|daisy|orchid|fern|banksia|wattle|frangipani|foxglove|poinciana|magnolia|strawberr|mushroom|fung|toadstool"),
    ("rainforest", "Rainforest", ["gg-forest", "gg-tropical", "gg-tropical-north"],
     r"rainforest|forest|fern|buttress|redwood|gorge|tree fern"),
    ("outback", "Outback & desert", [], r"outback|desert|red earth|dune|butte|mitten|sand ?blow|gravel road|4wd"),
    ("night", "Night sky", [], r"night|star|milky way|moon|dusk"),
    ("boats", "Boats & jetties", [], r"boat|yacht|sail|catamaran|jetty|pier|wharf|harbour|ship|kayak"),
]

TYPE_LABEL = [
    (r"canvas", "Canvas"), (r"framed", "Framed print"), (r"art print|fine art|poster|print", "Art print"),
    (r"wall art", "Wall art"), (r"mug", "Mug"), (r"coaster", "Coaster"), (r"towel", "Towel"),
    (r"calendar", "Calendar"), (r"sticker", "Sticker"), (r"phone|case", "Phone case"),
    (r"mouse ?pad", "Mouse pad"), (r"ornament", "Ornament"), (r"stubby|cooler", "Stubby cooler"),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(10)


def text_of(body):
    t = html.unescape(re.sub(r"<[^>]+>", " ", body or ""))
    return re.sub(r"\s+", " ", t).strip()


def clean_title(t):
    t = re.sub(r"\s*[-|–]\s*Gravel\s*&\s*Gum\s*$", "", t, flags=re.I).strip()
    return t


def type_of(p):
    hay = (p.get("product_type", "") + " " + p["title"]).lower()
    for pat, label in TYPE_LABEL:
        if re.search(pat, hay):
            return label
    return "Gift"


def design_name(titles):
    """Shortest product title with the product word stripped off the end."""
    best = None
    for t in titles:
        t = clean_title(t)
        t = re.sub(r"\s+(Gallery[- ]Wrapped |Fine Art |Framed |Blue-Inside |Black-Inside |Colour-Inside |"
                   r"Cork-Back |Matching |Beach |Hand |Large |Small )*(Canvas( Print)?|Art Print|Print|Poster|"
                   r"Wall Art|Mug|Coaster|Towel|Hand Towel|Phone Case|Mouse ?Pad|Ornament|Stubby Cooler|"
                   r"Sticker|Calendar)s?\b.*$", "", t, flags=re.I).strip(" -")
        if t and (best is None or len(t) < len(best)):
            best = t
    return best or clean_title(titles[0])


def main():
    products = []
    for page in range(1, 80):
        data = get(f"{STORE}/products.json?limit=250&page={page}")
        ps = data.get("products", [])
        if not ps:
            break
        products += ps
        time.sleep(2)
    else:
        sys.exit("Too many pages; refusing to write.")

    groups = defaultdict(list)
    for p in products:
        if p.get("vendor") != "Gravel & Gum":
            continue
        tags = [t.strip() for t in p.get("tags", [])]
        if "cpg-studio" in tags:  # studio line never on gravelandgum.com (55A)
            continue
        nums = [DESIGN.match(t).group(1) for t in tags if DESIGN.match(t)]
        if len(nums) != 1:  # calendars and sticker sheets cover many photos; not a single design
            continue
        groups["GG" + nums[0]].append(p)

    designs = []
    for code, ps in groups.items():
        tags = {t.lower() for p in ps for t in p.get("tags", [])}
        # prefer wall art for the picture and caption
        ps.sort(key=lambda p: (0 if "gg-site-only" in [t.lower() for t in p.get("tags", [])] else 1,
                               p.get("published_at") or ""))
        lead = ps[0]
        cap = ""
        for p in ps:
            body = text_of(p.get("body_html"))
            first = re.split(r"(?<=[.!?])\s", body, maxsplit=1)[0] if body else ""
            if first:
                cap = first[:220]
                break
        name = design_name([p["title"] for p in ps])
        place = ""
        m = re.search(r"([A-Z][A-Za-z' ]+,\s*(?:NSW|VIC|QLD|WA|SA|TAS|NT|ACT|New South Wales|Victoria|"
                      r"Queensland|Western Australia|South Australia|Tasmania|Northern Territory|USA|UK|"
                      r"England|Scotland|Wales|Mauritius|France|Italy)\b)", " ".join(text_of(p.get("body_html")) for p in ps))
        if m:
            place = m.group(1).strip()
        state = ""
        for k, v in STATES.items():
            if re.search(r"\b" + re.escape(k) + r"\b", place):
                state = v
                break
        hay = (name + " " + cap).lower()
        chips = [key for key, _lab, ctags, words in CHIPS
                 if tags & set(ctags) or re.search(words, hay)]
        img = None
        for p in ps:
            if p.get("images"):
                img = p["images"][0]["src"]
                break
        items = []
        for p in ps:
            prices = [float(v["price"]) for v in p.get("variants", []) if v.get("available")] or \
                     [float(v["price"]) for v in p.get("variants", [])]
            items.append({"title": clean_title(p["title"]), "type": type_of(p),
                          "url": f"{STORE}/products/{p['handle']}",
                          "from": min(prices) if prices else None,
                          "wall": "gg-site-only" in [t.lower() for t in p.get("tags", [])],
                          "image": (p["images"][0]["src"] if p.get("images") else None)})
        order = ["Canvas", "Art print", "Framed print", "Wall art", "Mug", "Coaster", "Towel", "Calendar", "Sticker"]
        items.sort(key=lambda i: (order.index(i["type"]) if i["type"] in order else 99, i["from"] or 0))
        prices = [i["from"] for i in items if i["from"]]
        designs.append({"code": code, "name": name, "place": place, "state": state, "caption": cap,
                        "chips": chips, "image": img, "from": min(prices) if prices else None,
                        "products": items,
                        "newest": max((p.get("published_at") or "") for p in ps)})
    designs.sort(key=lambda d: d["newest"], reverse=True)

    try:
        old_n = len(json.load(open(OUT)).get("designs", []))
    except Exception:
        old_n = 0
    if old_n and len(designs) < old_n / 2:
        sys.exit(f"Design count fell from {old_n} to {len(designs)}; refusing to write.")
    out = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": STORE,
           "chips": [{"key": k, "label": lab} for k, lab, _t, _w in CHIPS], "designs": designs}
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"{len(designs)} designs written")


if __name__ == "__main__":
    main()
