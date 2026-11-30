# purelife.market — handoff to Hermes (from Claude, 2026-11-30)

## What exists
- **Repo:** https://github.com/SamsonHaveland/purelife-market (branch `main`). Samson is switching it to private.
- **Stack:** static site, Python 3 standard library only. `python3 build.py` builds to `dist/`. `DRAFTS=1 python3 build.py` (or a Vercel preview build) also renders draft products, marked and noindexed.
- **Hosting:** `vercel.json` is set up (build `python3 build.py`, output `dist`). No Vercel project exists yet; it's waiting on Samson's Vercel team approval.
- **Do not** push the old Next.js build (t_a79a2784) to this repo. This static build replaces it.

## Files
| File | What it is |
|---|---|
| `build.py` | Builds every page: home, categories, product pages, guides, ingredient explainers, legal pages, sitemap, robots |
| `pls.py` | PureLife Score v0.1 calculator, built to Harry's written framework (02-scoring-framework.md). `python3 pls.py` runs its self-test |
| `products.json` | Product metadata: slug, name, brand, category, blurb, affiliate_link (`#` until a program is approved) |
| `evidence/*.json` | Per-ingredient regulatory findings with sources; the scorer reads these |
| `content/*.html` | Guides and ingredient articles. First line: `<!-- section \| slug \| title \| description -->` |
| `static/` | Approved brand kit: logo, favicons, social image |
| `style.css` | Approved palette (#171715 / #555552 / #6B9223 / #FFFFFF), 2px max radius, no shadows or gradients |

## Rules (approved by Samson)
- **Public gate:** PureLife Score ≥ 80 **and** confidence High or Moderate. Products without evidence never go public.
- **Written framework rules win** over Harry's sample evaluations, which don't follow them.
- **No house bans** on fluoride, SLS, baking soda or piroctone olamine. The score decides.
- **Disclosure, approved word for word:** "purelife.market earns a commission when you buy through our links. This does not affect which products we feature — a product must score 80+ on the PureLife Score to appear here."
- **Privacy policy:** approved in the adjusted version (no analytics, no contact form, email only). Add analytics only with Samson's approval and a policy update.
- No medical or "safe" claims. Every regulatory claim cites a source. Unknown means unknown, never a guess.

## Scoring rulings Claude made under the written rules (apply the same way)
- Health Canada glycerin entry = raw-material purity rule, not a concentration limit → no deduction.
- Named EU fragrance allergens (Reg. 2023/1545) in rinse-off products → −3 each, cap −8. Leave-on → −5 each, cap −15.
- Wintergreen oil (mostly methyl salicylate; EU Annex III/324, Health Canada 1%) with no stated concentration → restricted "unknown" (−15) in every toothpaste.
- Possible microplastic that can't be confirmed (Hume: Distarch Phosphate, Polyhydroxystearic Acid) → scored as a future-phase restriction (−7) and shown on the page as "not yet confirmed".
- Raw-material purity rules (EU III/61, III/123) → notes only.

## Current scores
| Product | Score | Status |
|---|---|---|
| HiBAR Fragrance-Free Sensitive Deodorant | 100 | Public |
| Humble Simply Unscented (Baking Soda-Free) | 100 | Public |
| Hume All Body Deodorant, Fragrance Free | 93 | Public |
| HiBAR Natural Deodorant, Bergamot & Cedar | 90 | Public (−10 undisclosed fragrance) |
| Desert Essence Tea Tree & Neem Toothpaste | 85 | Public (−15 wintergreen) |
| Native Unscented Deodorant | 85 | Public (−15 piroctone olamine, EU max 0.5% leave-on) |
| Davids Premium Toothpaste, Peppermint | 79 | Draft (−15 wintergreen, −6 mint allergens) |
| Dr. Bronner's All-One, Peppermint | 79 | Draft (−15 citric acid, Health Canada AHA entry; −6 allergens) |
| Tom's of Maine Whole Care Peppermint | 70 | Draft (−30: zinc citrate, sodium hydroxide) |
| Dr. Squatch Alpine Sage | — | Not scored: ingredient list came through a summarizer; check against the raw page or pack |
| Based Bodyworks Bergamot & Vanilla | — | Not scored: fragrance components not disclosed |

All confidence is Moderate: no product has a verified Open Beauty Facts barcode, so none can reach High.

## Open items before public launch (blocking)
1. **ECHA SVHC Candidate List and Endocrine Disruptor list:** only partly checked for every product (ECHA blocked bulk access). Do a full check of every ingredient in `evidence/*.json` and record the result in each ingredient's `sources`.
2. **IFRA** not checked for Native, Desert Essence or Tom's.
3. **Confirm the support@purelife.market inbox exists**; it's on the contact and privacy pages.

## Waiting on Samson
- Vercel team approval, then the preview deploy. Production deploy and DNS (GoDaddy → Vercel) need separate approval.
- Make the repo private.
- Which email account to send the Davids and Dr. Bronner's concentration requests from (drafts in the Claude chat). If either brand confirms it's within limits, change `restricted` to `"within"` with the email as the source, and the product moves to 94.
- Affiliate applications go one at a time with Samson's approval, and only after the site is live. Start with Hume (AWIN merchant 93545, 10%, 15-day cookie: the only rate confirmed from an official source). Every other rate is an aggregator lead and must be confirmed on the network first.

## How to add a product
1. Get the ingredient list from the manufacturer's own site.
2. Write findings into `evidence/<batch>.json` using the schema documented at the top of `pls.py`. Every ingredient needs a `sources` entry; `matched` is true only if found in CosIng, ECHA or Health Canada.
3. Add metadata to `products.json`.
4. Run `python3 pls.py && python3 build.py`. The build prints every score and whether it's public.
5. Check the page in a `DRAFTS=1` build, then commit.

## Records
- Notion: purelife.market › "Claude CEO operating plan — purelife.market" (strategy, decisions, status log)
- Notion: purelife.market › Claude handoff (Harry's framework files, as copied in by Hermes)
