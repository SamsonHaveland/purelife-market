"""PureLife Score (PLS) v0.1 — from 02-scoring-framework.md (written rules, not the sample evals).

Input: a product dict with per-ingredient findings that a human researched and sourced.
The calculator never looks anything up; missing findings = no deduction (missing-data rule 1).

ingredient finding keys (all optional):
  prohibited: list of lists it's on, e.g. ["EU-II", "CA"]       (Cat A)
  restricted: "unknown" | "over" | "within"                     (Cat B)
  svhc: bool, ed: bool                                          (Cat C)
  allergen: "above" | "below"                                   (Cat D, named allergen)
  microplastic: "banned" | "future" | "btm"                     (Cat E)
  ifra: "prohibited" | "restricted"                             (Cat F, restricted = over/unknown limit)
  concern_sources: int                                          (Cat G)
  cosmos_raw: bool                                              (Cat H)
  matched: bool  — matched to at least one primary source       (confidence)
product keys: ingredients (list), leave_on (bool), parfum_undisclosed (bool),
  certs (list of "cosmos" | "nordic_swan" | "natrue" | "eu_ecolabel"), obf_verified (bool)
"""

VERSION = "0.1"


def confidence(p):
    ings = p.get("ingredients") or []
    if not ings:
        return "Insufficient"
    frac = sum(1 for i in ings if i.get("matched")) / len(ings)
    if frac >= 0.8 and p.get("obf_verified"):
        return "High"
    if frac >= 0.5:
        return "Moderate"
    if frac >= 0.2:
        return "Low"
    return "Insufficient"


def score(p):
    """Return (score or None, confidence, breakdown). None = Insufficient Evidence."""
    conf = confidence(p)
    if conf == "Insufficient":
        return None, conf, {}
    ings, b = p["ingredients"], {}

    # A — prohibited. Framework only defines EU Annex II + another list (=0) and exactly one list (-60).
    # ponytail: 2+ non-EU lists is undefined in v0.1; treated as single-source -60 until Harry rules.
    for i in ings:
        lists = i.get("prohibited") or []
        if "EU-II" in lists and len(lists) >= 2:
            return 0, conf, {"A": "auto-zero"}
    if any(i.get("prohibited") for i in ings):
        b["A"] = -60

    # B — restricted, cap 30
    unk = sum(1 for i in ings if i.get("restricted") == "unknown")
    over = sum(1 for i in ings if i.get("restricted") == "over")
    b["B"] = -min(30, 15 * unk + 25 * over)

    # C — SVHC -20 each (cap 25); ED-only -10 each (cap 15); category cap 25
    sv = sum(1 for i in ings if i.get("svhc"))
    ed = sum(1 for i in ings if i.get("ed") and not i.get("svhc"))
    b["C"] = -min(25, min(25, 20 * sv) + min(15, 10 * ed))

    # D — fragrance, cap 15
    above = sum(1 for i in ings if i.get("allergen") == "above")
    low = sum(1 for i in ings if i.get("allergen") == "below")
    if not p.get("leave_on"):  # rinse-off: lower exposure rate for all named allergens
        low, above = low + above, 0
    d = min(15, 5 * above) + min(8, 3 * low)
    if p.get("parfum_undisclosed") and p.get("leave_on"):
        d += 10
    b["D"] = -min(15, d)

    # E — microplastics, worst finding, cap 10
    e = {"banned": 10, "future": 7, "btm": 5}
    b["E"] = -max([e[i["microplastic"]] for i in ings if i.get("microplastic")] or [0])

    # F — IFRA, cap 10
    f = sum(8 if i.get("ifra") == "prohibited" else 5 for i in ings if i.get("ifra"))
    b["F"] = -min(10, f)

    # G — multi-jurisdiction concordance, worst ingredient, cap 10
    g = [10 if i.get("concern_sources", 0) >= 5 else 5 for i in ings if i.get("concern_sources", 0) >= 3]
    b["G"] = -max(g or [0])

    # H — bonuses, cap +10
    certs = set(p.get("certs") or [])
    h = (8 if "cosmos" in certs else 0) + (5 if "nordic_swan" in certs else 0)
    h += 3 if certs & {"natrue", "eu_ecolabel"} else 0
    h += min(3, sum(1 for i in ings if i.get("cosmos_raw")))
    b["H"] = min(10, h)

    return max(0, min(100, 100 + sum(b.values()))), conf, b


def label(s):
    if s is None:
        return "Insufficient Evidence"
    return "Clean" if s >= 80 else "Mostly clean" if s >= 60 else "Mixed" if s >= 40 else "Concern" if s >= 20 else "High concern"


if __name__ == "__main__":
    ok = lambda **k: {"matched": True, **k}
    # no ingredients -> Insufficient, no number
    assert score({"ingredients": []})[0] is None
    # <20% matched -> Insufficient
    assert score({"ingredients": [{"matched": False}] * 9 + [ok()]})[0] is None
    # clean 4-ingredient product -> 100, Moderate without OBF
    s, c, _ = score({"ingredients": [ok()] * 4})
    assert (s, c) == (100, "Moderate")
    assert confidence({"ingredients": [ok()] * 4, "obf_verified": True}) == "High"
    # A: EU Annex II + Canada -> 0
    assert score({"ingredients": [ok(prohibited=["EU-II", "CA"])]})[0] == 0
    # B: three unknown restricted -> capped -30
    assert score({"ingredients": [ok(restricted="unknown")] * 3})[0] == 70
    # D: 5 leave-on allergens above threshold -> capped -15
    assert score({"leave_on": True, "ingredients": [ok(allergen="above")] * 5})[0] == 85
    # D: 5 rinse-off allergens -> -3 each capped -8
    assert score({"leave_on": False, "ingredients": [ok(allergen="above")] * 5})[0] == 92
    # H: bonus can't push past 100
    assert score({"certs": ["cosmos", "nordic_swan"], "ingredients": [ok()]})[0] == 100
    # labels
    assert [label(x) for x in (None, 80, 79, 40, 19)] == ["Insufficient Evidence", "Clean", "Mostly clean", "Mixed", "High concern"]
    print("pls self-check ok")
