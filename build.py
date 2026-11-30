#!/usr/bin/env python3
"""Build purelife.market into dist/. Stdlib only.

Products live in products.json. A product is public only when
score_verified is true and yuka_score >= 75. Vercel preview builds
(VERCEL_ENV=preview) or DRAFTS=1 also render drafts, marked and noindexed.
"""
import html, json, os, shutil
from datetime import date
from pathlib import Path

SITE = "https://purelife.market"
ROOT = Path(__file__).parent
OUT = ROOT / "dist"
SHOW_DRAFTS = os.environ.get("DRAFTS") == "1" or os.environ.get("VERCEL_ENV") == "preview"
PASS = 75
YUKA_METHOD = "https://help.yuka.io/l/en/article/2t20ixn5y5-evualuation-cosmetic-products"

CATS = {
    "sunscreen": ("Sunscreen", "Sunscreens that score 75 or higher on Yuka, checked in the app and dated."),
    "moisturizer": ("Moisturizer", "Moisturizers that score 75 or higher on Yuka, checked in the app and dated."),
    "cleanser": ("Cleanser", "Cleansers that score 75 or higher on Yuka, checked in the app and dated."),
    "deodorant": ("Deodorant", "Deodorants that score 75 or higher on Yuka, checked in the app and dated."),
    "toothpaste": ("Toothpaste", "Toothpastes that score 75 or higher on Yuka, checked in the app and dated."),
    "makeup": ("Makeup", "Foundations, mascaras and lip products that score 75 or higher on Yuka, checked in the app and dated."),
}

e = html.escape


def is_public(p):
    return bool(p["score_verified"]) and isinstance(p["yuka_score"], int) and p["yuka_score"] >= PASS


def tier(score):
    # Yuka's own labels: excellent >=75, good 50-75, mediocre 25-50, bad <25
    if score is None:
        return "pending", "Score pending"
    if score >= 75:
        return "good", "Excellent"
    if score >= 50:
        return "good", "Good"
    if score >= 25:
        return "moderate", "Mediocre"
    return "poor", "Bad"


def badge(p, size="sm"):
    cls, label = tier(p["yuka_score"] if p["score_verified"] else None)
    num = p["yuka_score"] if p["score_verified"] else "&mdash;"
    when = f'<span class="badge-date">Checked {e(p["yuka_score_date"])}</span>' if p["score_verified"] else ""
    return (f'<a class="badge badge-{size} t-{cls}" href="/how-we-score/" title="How we score">'
            f'<span class="badge-num">{num}</span></a>'
            f'<span class="badge-meta"><span class="label">{label}</span>{when}</span>')


def buy(p):
    if p["affiliate_link"] in (None, "", "#"):
        return '<p class="buy-off">Where to buy: link coming soon</p>'
    return (f'<a class="btn" href="{e(p["affiliate_link"])}" rel="sponsored nofollow noopener" target="_blank">'
            f'Check price at retailer</a>'
            '<p class="micro">Affiliate link. We may earn a commission at no extra cost to you. '
            '<a href="/affiliate-disclosure/">Disclosure</a></p>')


def card(p):
    return (f'<article class="card"><div class="card-score">{badge(p)}</div>'
            f'<p class="label">{e(p["brand"])}</p>'
            f'<h3><a href="/products/{p["slug"]}/">{e(p["name"])}</a></h3>'
            + ('<p class="draft-tag">Draft, not public</p>' if not is_public(p) else "") + '</article>')


NAV = "".join(f'<a href="/category/{k}/">{v[0]}</a>' for k, v in CATS.items())


def page(path, title, desc, body, noindex=False):
    canon = SITE + path
    robots = '<meta name="robots" content="noindex">' if (noindex or SHOW_DRAFTS) else ""
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">{robots}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:type" content="website">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css"></head><body>
{'<div class="preview-bar">Preview build: draft products shown. Not public.</div>' if SHOW_DRAFTS else ''}
<header class="wrap head"><a class="logo" href="/">purelife<span class="dot"></span></a>
<nav>{NAV}<a href="/how-we-score/">How we score</a></nav></header>
<main class="wrap">{body}</main>
<footer class="wrap foot"><p>Scores are from the Yuka app, checked in-app on the date shown. purelife.market is independent and not affiliated with Yuka.</p>
<p><a href="/about/">About</a> <a href="/how-we-score/">How we score</a> <a href="/affiliate-disclosure/">Affiliate disclosure</a>
<a href="/privacy-policy/">Privacy</a> <a href="/contact/">Contact</a></p><p class="micro">&copy; {date.today().year} purelife.market</p></footer>
</body></html>"""
    f = OUT / path.strip("/") / "index.html" if path != "/404" else OUT / "404.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc)


def build():
    products = json.loads((ROOT / "products.json").read_text())
    shown = [p for p in products if is_public(p) or SHOW_DRAFTS]
    public = [p for p in products if is_public(p)]
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copy(ROOT / "style.css", OUT / "style.css")

    empty = '<p class="empty">Our first verified picks are being checked now. Nothing appears here until its Yuka score has been confirmed in the app.</p>'
    grid = lambda ps: f'<div class="grid">{"".join(card(p) for p in ps)}</div>' if ps else empty

    page("/", "purelife.market | Beauty products that actually pass",
         "Personal care products that score 75+ on Yuka, each checked in the app and dated.", f"""
<section class="hero"><h1>Products that actually pass.</h1>
<p class="sub">Every product we recommend has been checked in Yuka. Here's what cleared the bar.</p>
<a class="btn" href="#picks">See top-rated products</a></section>
<section class="how"><h2>How it works</h2><ol class="steps">
<li><span class="label">01</span><h3>We scan it</h3><p>Every product is scanned in the Yuka app, one SKU at a time.</p></li>
<li><span class="label">02</span><h3>It has to score 75+</h3><p>Yuka calls 75 and above Excellent. Anything lower isn't featured.</p></li>
<li><span class="label">03</span><h3>We show the date</h3><p>Each score carries the date we checked it. If it changes, we update the page.</p></li>
</ol><p><a href="/how-we-score/">Read how we score</a></p></section>
<section id="picks"><h2>Top-rated picks</h2>{grid(shown)}</section>
<section><h2>Browse by category</h2><div class="cats">{''.join(f'<a href="/category/{k}/">{v[0]}</a>' for k, v in CATS.items())}</div></section>""")

    for k, (name, intro) in CATS.items():
        ps = [p for p in shown if p["category"] == k]
        page(f"/category/{k}/", f"{name} that score 75+ on Yuka | purelife.market", intro,
             f'<h1>{name}</h1><p class="sub">{e(intro)}</p>{grid(ps)}')

    for p in products:
        if not (is_public(p) or SHOW_DRAFTS):
            continue
        src = (f'<a href="{e(p["ingredient_source_url"])}" rel="noopener" target="_blank">Open Beauty Facts listing</a>'
               if p["ingredient_source_url"] else "Ingredient source: label scan pending")
        draft = '' if is_public(p) else (
            '<div class="draft">Draft, not public. Yuka score not yet confirmed with a scan date and exact variant.'
            + (f' Screenshot evidence: {p["screenshot_score"]}/100.' if p.get("screenshot_score") else '')
            + (f' {e(p["note"])}' if p.get("note") else '') + '</div>')
        title = f'{p["brand"]} {p["name"]} review: Yuka score | purelife.market'
        page(f"/products/{p['slug']}/", title, f'{p["brand"]} {p["name"]}: Yuka score, ingredients and where to buy.', f"""
{draft}<p class="label"><a href="/category/{p['category']}/">{CATS[p['category']][0]}</a> &middot; {e(p['brand'])}</p>
<h1>{e(p['name'])}</h1><div class="score-row">{badge(p, 'lg')}</div>
<p class="micro">This page may contain affiliate links. <a href="/affiliate-disclosure/">Disclosure</a></p>
<section><h2>What we checked</h2><p>We scanned this product in the Yuka app and recorded the score and date shown above.
Ingredient information comes from the product label or Open Beauty Facts.</p><p>{src}</p></section>
<section>{buy(p)}</section>""", noindex=not is_public(p))

    page("/how-we-score/", "How we score | purelife.market", "How purelife.market picks products using Yuka scores.", f"""
<h1>How we score</h1>
<p>We use the Yuka app's cosmetics score, which rates a product from 0 to 100 by analyzing every ingredient in it.
<a href="{YUKA_METHOD}" rel="noopener" target="_blank">Read Yuka's methodology</a>.</p>
<table class="tiers"><tr><td><span class="sw t-good"></span>75&ndash;100</td><td>Excellent</td></tr>
<tr><td><span class="sw t-good"></span>50&ndash;74</td><td>Good</td></tr>
<tr><td><span class="sw t-moderate"></span>25&ndash;49</td><td>Mediocre</td></tr>
<tr><td><span class="sw t-poor"></span>0&ndash;24</td><td>Bad</td></tr></table>
<h2>Our rules</h2><ul>
<li>We only feature products scoring 75 or higher.</li>
<li>Every score is checked in the app by us, for the exact product, and dated. We never estimate a score.</li>
<li>Ingredient details come from the product label or Open Beauty Facts.</li>
<li>Scores change when products are reformulated. We re-check and update the page.</li>
<li>No brand can pay to be featured or to change what we say.</li></ul>
<p>A Yuka score is one view of a formula, not medical advice. Talk to a dermatologist about your own skin.</p>""")

    page("/about/", "About | purelife.market", "purelife.market is an independent clean beauty guide.", """
<h1>About</h1><p>purelife.market is an independent clean beauty guide.</p>
<p>We use Yuka, the ingredient-scanning app, to find personal care products that actually pass. Every product we feature
has been checked in Yuka. We show you the score, the date we checked it, and where to buy it.</p>
<p>Our standard is simple: a Yuka score of 75 or above, with ingredients sourced from the product label or Open Beauty Facts.
If a product doesn't clear that bar, we don't recommend it. If the score changes, we update the page.</p>
<p>We may earn a commission when you buy through our links. That's how the site stays independent. Brands can't pay
for placement, and no score on this site is ever estimated or changed to suit a partnership.</p>""")

    page("/affiliate-disclosure/", "Affiliate disclosure | purelife.market", "How purelife.market earns money.", """
<h1>Affiliate disclosure</h1>
<p>Some links on purelife.market are affiliate links. If you click one and buy something, we may earn a commission at no
additional cost to you.</p><p>Affiliate relationships don't influence which products we feature or the scores we report.
Every featured product is checked in the Yuka app, and we never accept payment from brands to feature a product or improve its listing.</p>
<p>Scores come from the Yuka app and ingredient information from the product label or Open Beauty Facts. Each score is
dated on its product page. purelife.market is not affiliated with or endorsed by Yuka.</p>""")

    page("/privacy-policy/", "Privacy policy | purelife.market", "purelife.market privacy policy.", f"""
<h1>Privacy policy</h1><p class="micro">Last updated {date.today().isoformat()}</p>
<p>purelife.market doesn't ask you to create an account, and it doesn't set its own tracking or advertising cookies.</p>
<p><strong>Server logs.</strong> Our host may keep standard request logs (such as IP address and browser type) for security and to operate the site.</p>
<p><strong>Fonts.</strong> Pages load fonts from Google Fonts, which receives your IP address when the fonts are fetched.</p>
<p><strong>Affiliate links.</strong> When you click a link to a retailer, that retailer or its affiliate network may set cookies under its own privacy policy.</p>
<p><strong>Email.</strong> If you email us, we use your message and address only to reply.</p>
<p>We don't sell your personal information. Questions: <a href="mailto:support@purelife.market">support@purelife.market</a>.</p>""")

    page("/contact/", "Contact | purelife.market", "Contact purelife.market.", """
<h1>Contact</h1><p>Have a product you'd like us to check? A score you've seen change? A question about an ingredient?
Email <a href="mailto:support@purelife.market">support@purelife.market</a>.</p>
<p class="micro">We don't accept payment from brands for reviews or featured placements.</p>""")

    page("/404", "Not found | purelife.market", "Page not found.", '<h1>Page not found</h1><p><a href="/">Back to the homepage</a></p>', noindex=True)

    urls = ["/", "/how-we-score/", "/about/", "/affiliate-disclosure/", "/privacy-policy/", "/contact/"]
    urls += [f"/category/{k}/" for k in CATS] + [f"/products/{p['slug']}/" for p in public]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls) + "</urlset>\n")
    (OUT / "robots.txt").write_text(("User-agent: *\nDisallow: /\n") if SHOW_DRAFTS else f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(shown)} product(s) shown, {len(public)} public, drafts={'on' if SHOW_DRAFTS else 'off'}")


if __name__ == "__main__":
    # self-check: the publish gate
    assert not is_public({"score_verified": False, "yuka_score": 90})
    assert not is_public({"score_verified": True, "yuka_score": 74})
    assert not is_public({"score_verified": True, "yuka_score": None})
    assert is_public({"score_verified": True, "yuka_score": 75})
    build()
