#!/usr/bin/env python3
"""Build purelife.market into dist/. Stdlib only.

products.json   product metadata (name, brand, category, links)
evidence/*.json per-ingredient regulatory findings, merged by slug
content/*.html  guides and ingredient explainers (first line: <!-- section|slug|title|description -->)

A product is public only when it has evidence, a PureLife Score >= PASS and
confidence High or Moderate. Vercel preview builds (VERCEL_ENV=preview) or
DRAFTS=1 also render drafts, marked and noindexed.
"""
import html, json, os, shutil
from datetime import date
from pathlib import Path

import pls

SITE = "https://purelife.market"
ROOT = Path(__file__).parent
OUT = ROOT / "dist"
SHOW_DRAFTS = os.environ.get("DRAFTS") == "1" or os.environ.get("VERCEL_ENV") == "preview"
PASS = 80
OK_CONF = {"High", "Moderate"}
DISCLOSURE = ("purelife.market earns a commission when you buy through our links. This does not affect which "
              f"products we feature — a product must score {PASS}+ on the PureLife Score to appear here.")

CATS = {
    "deodorant": ("Deodorant", "Aluminum-free deodorants that clear our PureLife Score, with every ingredient checked."),
    "toothpaste": ("Toothpaste", "Toothpastes that clear our PureLife Score, with every ingredient checked."),
}
TONE = {"Clean": "good", "Mostly clean": "ok", "Mixed": "moderate", "Concern": "poor", "High concern": "poor"}
e = html.escape


def load_products():
    ev = {}
    for f in sorted((ROOT / "evidence").glob("*.json")):
        for p in json.loads(f.read_text())["products"]:
            ev[p["slug"]] = p
    out = []
    for p in json.loads((ROOT / "products.json").read_text()):
        p = {**p, "evidence": ev.get(p["slug"])}
        if p["evidence"]:
            p["score"], p["confidence"], p["breakdown"] = pls.score(p["evidence"])
        else:
            p["score"], p["confidence"], p["breakdown"] = None, "Not yet scored", {}
        p["public"] = p["score"] is not None and p["score"] >= PASS and p["confidence"] in OK_CONF
        out.append(p)
    return sorted(out, key=lambda p: (not p["public"], -(p["score"] or -1), p["brand"]))


def badge(p, size="sm"):
    lab = pls.label(p["score"]) if p["evidence"] else "Not yet scored"
    tone = TONE.get(lab, "pending")
    num = p["score"] if p["score"] is not None else "&mdash;"
    meta = f'<span class="badge-date">{e(p["confidence"])} confidence</span>' if p["score"] is not None else ""
    return (f'<a class="badge badge-{size} t-{tone}" href="/how-we-score/" title="How the PureLife Score works">'
            f'<span class="badge-num">{num}</span></a>'
            f'<span class="badge-meta"><span class="label">{lab}</span>{meta}</span>')


def buy(p):
    if p.get("affiliate_link") in (None, "", "#"):
        return '<p class="buy-off">Where to buy: retailer link coming soon.</p>'
    return (f'<a class="btn" href="{e(p["affiliate_link"])}" rel="sponsored nofollow noopener" target="_blank">'
            f'Check price</a><p class="micro">{e(DISCLOSURE)} <a href="/affiliate-disclosure/">Disclosure</a></p>')


def card(p):
    return (f'<article class="card"><div class="card-score">{badge(p)}</div>'
            f'<p class="label">{e(p["brand"])}</p>'
            f'<h3><a href="/products/{p["slug"]}/">{e(p["name"])}</a></h3>'
            + ('' if p["public"] else '<p class="draft-tag">Draft, not public</p>') + '</article>')


def load_content():
    items = []
    for f in sorted((ROOT / "content").glob("*.html")):
        head, body = f.read_text().split("\n", 1)
        section, slug, title, desc = [x.strip() for x in head.strip("<!-> \n").split("|")]
        items.append({"section": section, "slug": slug, "title": title, "desc": desc, "body": body})
    return items


NAV = ('<a href="/category/deodorant/">Deodorant</a><a href="/category/toothpaste/">Toothpaste</a>'
       '<a href="/guides/">Guides</a><a href="/ingredients/">Ingredients</a><a href="/how-we-score/">How we score</a>')


def page(path, title, desc, body, noindex=False, schema=None):
    canon = SITE + path
    robots = '<meta name="robots" content="noindex">' if (noindex or SHOW_DRAFTS) else ""
    ld = f'<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else ""
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">{robots}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:type" content="website">
<meta property="og:image" content="{SITE}/purelife-social.png"><meta name="twitter:card" content="summary">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon.ico" sizes="any">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">{ld}</head><body>
{'<div class="preview-bar">Preview build: drafts shown. Not public.</div>' if SHOW_DRAFTS else ''}
<header class="wrap head"><a class="logo" href="/"><img src="/purelife-master.svg" alt="purelife.market" width="184" height="50"></a>
<nav>{NAV}</nav></header>
<main class="wrap">{body}</main>
<footer class="wrap foot"><p>{e(DISCLOSURE)}</p>
<p><a href="/about/">About</a> <a href="/how-we-score/">How we score</a> <a href="/affiliate-disclosure/">Affiliate disclosure</a>
<a href="/privacy-policy/">Privacy</a> <a href="/contact/">Contact</a></p>
<p class="micro">PureLife Scores summarize published regulatory findings. They are not medical advice. &copy; {date.today().year} purelife.market</p></footer>
</body></html>"""
    f = OUT / "404.html" if path == "/404" else OUT / path.strip("/") / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc)


FLAG_TEXT = {
    "prohibited": lambda v: f"Prohibited on: {', '.join(v)}" if v else "",
    "restricted": lambda v: {"unknown": "Restricted ingredient, concentration not stated on label",
                             "within": "Restricted ingredient, stated concentration within the limit",
                             "over": "Restricted ingredient, above the limit"}.get(v, ""),
    "svhc": lambda v: "On the ECHA substances of very high concern list" if v else "",
    "ed": lambda v: "On the ECHA endocrine disruptor assessment list" if v else "",
    "allergen": lambda v: "Declared EU fragrance allergen" if v else "",
    "microplastic": lambda v: "Synthetic polymer covered by microplastics rules" if v else "",
    "ifra": lambda v: f"IFRA {v}" if v else "",
}


def ingredient_rows(ev):
    rows = []
    for i in ev["ingredients"]:
        flags = [t for k, fn in FLAG_TEXT.items() if (t := fn(i.get(k)))]
        if i.get("unconfirmed"):
            flags = ["Possible microplastic, not yet confirmed (scored cautiously)"]
        srcs = " ".join(f'<a href="{e(s["url"])}" rel="noopener" target="_blank">{e(s["name"])}</a>' for s in i.get("sources", []))
        status = "flag" if flags else ("ok" if i.get("matched") else "unk")
        txt = "; ".join(flags) if flags else ("No restriction found" if i.get("matched") else "Not found in evaluated sources")
        rows.append(f'<tr class="ing-{status}"><td>{e(i["inci"])}</td><td>{e(txt)}<br><span class="micro">{e(i.get("notes", ""))}</span></td><td class="micro">{srcs}</td></tr>')
    return "".join(rows)


def build():
    products = load_products()
    content = load_content()
    shown = [p for p in products if p["public"] or SHOW_DRAFTS]
    public = [p for p in products if p["public"]]
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copy(ROOT / "style.css", OUT / "style.css")
    for f in (ROOT / "static").iterdir():
        shutil.copy(f, OUT / f.name)

    empty = '<p class="empty">Our first picks are being scored now. A product appears here only after every ingredient has been checked.</p>'
    grid = lambda ps: f'<div class="grid">{"".join(card(p) for p in ps)}</div>' if ps else empty
    tiles = lambda sec: "".join(f'<a class="tile" href="/{sec}/{c["slug"]}/"><h3>{e(c["title"])}</h3><p>{e(c["desc"])}</p></a>'
                                for c in content if c["section"] == sec)

    page("/", "purelife.market | Cleaner everyday essentials, with the evidence shown",
         "Everyday personal care we've checked ingredient by ingredient against the world's strictest cosmetics rules.", f"""
<section class="hero"><p class="label">Clean living, without the guesswork</p>
<h1>Cleaner everyday essentials.<br>Evidence shown.</h1>
<p class="sub">We check every ingredient in the things you use daily against the world's strictest cosmetics rules, then show you exactly what we found. No hype, no paid placements.</p>
<a class="btn" href="#picks">See the picks</a> <a class="btn-ghost" href="/how-we-score/">How we score</a></section>
<section class="how"><h2>How the PureLife Score works</h2><ol class="steps">
<li><span class="label">01</span><h3>Every ingredient, checked</h3><p>We look up each ingredient in the EU, Canadian and other non-US regulatory lists.</p></li>
<li><span class="label">02</span><h3>Scored the same way every time</h3><p>Fixed, published rules turn those findings into a score out of 100. No opinions, no sponsors.</p></li>
<li><span class="label">03</span><h3>Only {PASS}+ makes the cut</h3><p>Products we feature score {PASS} or higher, and we show you every finding and source.</p></li>
</ol></section>
<section id="picks"><h2>The picks</h2>{grid(shown)}</section>
<section><h2>Start here</h2><div class="tiles">{tiles("guides")}</div></section>
<section><h2>Know your ingredients</h2><div class="tiles">{tiles("ingredients")}</div></section>""")

    for k, (name, intro) in CATS.items():
        page(f"/category/{k}/", f"Clean {name.lower()} that passes the PureLife Score | purelife.market", intro,
             f'<h1>{name}</h1><p class="sub">{e(intro)}</p>{grid([p for p in shown if p["category"] == k])}')

    for p in products:
        if not (p["public"] or SHOW_DRAFTS):
            continue
        ev = p["evidence"]
        if not p["public"]:
            why = ("it hasn't been scored yet" if not ev else
                   f"its confidence is {p['confidence']}" if p["confidence"] not in OK_CONF else f"it scored below {PASS}")
            draft = f'<div class="draft">Draft, not public: {why}.{" " + e(p["note"]) if p.get("note") else ""}</div>'
        else:
            draft = ""
        if ev:
            n = len(ev["ingredients"])
            flagged = sum(1 for i in ev["ingredients"] if any(fn(i.get(k)) for k, fn in FLAG_TEXT.items()))
            detail = f"""<section><h2>What we found</h2>
<p>{n} ingredients checked. {flagged or 'None'} flagged. Ingredient list from the
<a href="{e(ev['ingredient_list_source'])}" rel="noopener" target="_blank">manufacturer</a>, checked {e(ev['ingredient_list_checked'])}.
Scored with PureLife Score v{pls.VERSION}.</p>
<div class="table-wrap"><table class="ings"><tr><th>Ingredient</th><th>Finding</th><th>Sources</th></tr>{ingredient_rows(ev)}</table></div></section>"""
        else:
            detail = "<section><h2>What we found</h2><p>Not scored yet.</p></section>"
        page(f"/products/{p['slug']}/", f'{p["brand"]} {p["name"]}: PureLife Score and ingredients | purelife.market',
             f'{p["brand"]} {p["name"]}: PureLife Score, every ingredient checked, and where to buy.', f"""
{draft}<p class="label crumb"><a href="/category/{p['category']}/">{CATS[p['category']][0]}</a> &middot; {e(p['brand'])}</p>
<h1>{e(p['name'])}</h1><div class="score-row">{badge(p, 'lg')}</div>
{f'<p class="sub">{e(p["blurb"])}</p>' if p.get("blurb") else ''}
<section>{buy(p)}</section>{detail}""", noindex=not p["public"])

    for sec, title, intro in (("guides", "Guides", "Plain-English guides to cleaner everyday essentials."),
                              ("ingredients", "Ingredients", "What common ingredients do, and what regulators outside the US say about them.")):
        page(f"/{sec}/", f"{title} | purelife.market", intro, f'<h1>{title}</h1><p class="sub">{intro}</p><div class="tiles">{tiles(sec)}</div>')
    for c in content:
        page(f"/{c['section']}/{c['slug']}/", f"{c['title']} | purelife.market", c["desc"],
             f'<article class="prose"><p class="label"><a href="/{c["section"]}/">{c["section"].title()}</a></p><h1>{e(c["title"])}</h1>{c["body"]}</article>',
             schema={"@context": "https://schema.org", "@type": "Article", "headline": c["title"], "description": c["desc"],
                     "publisher": {"@type": "Organization", "name": "purelife.market"}})

    page("/how-we-score/", "How the PureLife Score works | purelife.market", "How purelife.market scores products, ingredient by ingredient.", f"""
<article class="prose"><h1>How the PureLife Score works</h1>
<p>The PureLife Score is our own 0&ndash;100 rating. We check every ingredient on a product's label against published non-US regulatory
lists, then apply fixed rules. Same ingredients in, same score out, every time.</p>
<h2>What we check</h2><ul>
<li><strong>Banned ingredients</strong> under the EU Cosmetics Regulation (Annex II) and Canada's Cosmetic Ingredient Hotlist.</li>
<li><strong>Restricted ingredients</strong> (EU Annexes III and V, Canada's restricted list), and whether the label shows they're within limits.</li>
<li><strong>Substances of concern</strong> on the EU chemicals agency (ECHA) candidate and endocrine-disruptor assessment lists.</li>
<li><strong>Fragrance allergens</strong> named in EU rules, and undisclosed "fragrance" on leave-on products.</li>
<li><strong>Microplastics</strong> covered by the EU restriction, and fragrance materials restricted by IFRA standards.</li>
<li><strong>Bonuses</strong> for verified certifications such as COSMOS, Nordic Swan, NATRUE and EU Ecolabel.</li></ul>
<h2>The scale</h2><table class="tiers">
<tr><td><span class="sw t-good"></span>80&ndash;100</td><td>Clean</td></tr><tr><td><span class="sw t-ok"></span>60&ndash;79</td><td>Mostly clean</td></tr>
<tr><td><span class="sw t-moderate"></span>40&ndash;59</td><td>Mixed</td></tr><tr><td><span class="sw t-poor"></span>0&ndash;39</td><td>Concern / High concern</td></tr></table>
<p>We only feature products scoring {PASS} or higher.</p>
<h2>Confidence</h2><p>Each score carries a confidence level based on how much of the ingredient list we could match to official sources.
If we can't evaluate enough of it, we show "Insufficient evidence" instead of a number. Missing data never counts as a pass.</p>
<h2>What the score is not</h2><p>It summarizes what regulators have published about ingredients. It doesn't measure how well a product works, and it isn't
medical advice. Ingredient concentrations usually aren't on labels, so the score is cautious where the label is silent.</p>
<h2>Independence</h2><p>No brand can pay to be scored, featured or ranked. Every finding links to its source. Formulas change, so we re-check products regularly.</p></article>""")

    page("/about/", "About | purelife.market", "purelife.market helps you choose cleaner everyday essentials, with the evidence shown.", """
<article class="prose"><h1>About purelife.market</h1>
<p>Reading an ingredient list shouldn't need a chemistry degree. purelife.market does the homework: we check what's in everyday
personal care products against the world's strictest cosmetics rules, and show you exactly what we found.</p>
<p>We built our own scoring system, the PureLife Score, so every product is judged by the same published rules. A product has to
score 80 or higher to appear here, and every finding links to its source.</p>
<p>We may earn a commission when you buy through our links. That's how we keep the site free and independent. Brands can't pay
for placement, and commissions never change a score.</p></article>""")

    page("/affiliate-disclosure/", "Affiliate disclosure | purelife.market", "How purelife.market earns money.",
         f'<article class="prose"><h1>Affiliate disclosure</h1><p>{e(DISCLOSURE)}</p>'
         '<p>No brand can pay to be featured, scored or ranked.</p></article>')

    page("/privacy-policy/", "Privacy policy | purelife.market", "purelife.market privacy policy.", f"""
<article class="prose"><h1>Privacy policy</h1><p class="micro">Last updated {date.today().strftime('%B %Y')}</p>
<h2>1. What we collect</h2><p>purelife.market collects minimal data. We don't use analytics or advertising cookies. We don't collect personal
information unless you email us, in which case we collect only what you send (such as your name and email address).</p>
<h2>2. Affiliate links and cookies</h2><p>Affiliate links on this site may set a session cookie from the affiliate network when you click through.
This is how commissions are tracked. These cookies are set by the third-party network, not by purelife.market. See each network's privacy policy for details.</p>
<h2>3. Hosting and fonts</h2><p>Our hosting provider may keep standard server logs (such as IP address and browser type) to operate and secure the site.
Pages load fonts from Google Fonts, which receives your IP address when fonts are fetched.</p>
<h2>4. Data sharing</h2><p>We do not sell your data. We do not share personal information with third parties except to operate the site, and only to the extent necessary.</p>
<h2>5. Your rights</h2><p>If you've emailed us, you may request deletion at any time by emailing us. We will respond within 30 days.</p>
<h2>6. Changes to this policy</h2><p>We may update this policy from time to time. The "last updated" date at the top of this page will reflect any changes.</p>
<h2>7. Contact</h2><p>Questions about this policy? Email <a href="mailto:support@purelife.market">support@purelife.market</a>.</p></article>""")

    page("/contact/", "Contact | purelife.market", "Contact purelife.market.", """
<article class="prose"><h1>Contact</h1><p>Want us to score a product? Spotted a formula change? Question about an ingredient?
Email <a href="mailto:support@purelife.market">support@purelife.market</a>.</p>
<p class="micro">We don't accept payment from brands for reviews, scores or placements.</p></article>""")

    page("/404", "Not found | purelife.market", "Page not found.", '<h1>Page not found</h1><p><a href="/">Back to the homepage</a></p>', noindex=True)

    urls = ["/", "/how-we-score/", "/about/", "/affiliate-disclosure/", "/privacy-policy/", "/contact/", "/guides/", "/ingredients/"]
    urls += [f"/category/{k}/" for k in CATS] + [f"/products/{p['slug']}/" for p in public]
    urls += [f"/{c['section']}/{c['slug']}/" for c in content]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls) + "</urlset>\n")
    (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n" if SHOW_DRAFTS else f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built: {len(shown)} products shown, {len(public)} public, {len(content)} articles, drafts={'on' if SHOW_DRAFTS else 'off'}")
    for p in products:
        print(f"  {p['slug']}: {p['score']} {p['confidence']} public={p['public']}")


if __name__ == "__main__":
    build()
