# purelife.market

Static site. `python3 build.py` builds to `dist/` (stdlib only).
Edit products in `products.json`. A product goes public only when `score_verified` is true and `yuka_score` >= 75.
Preview builds (`DRAFTS=1` or Vercel preview) show drafts, noindexed.
