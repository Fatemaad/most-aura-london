"""score everyone from the committed data. no api keys needed.

reads  data/profiles.csv, data/shipping_counts.csv
writes data/scores.csv
"""
import csv
import math
import statistics as st
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

AS_OF = date(2026, 11, 30)          # end of the data window
SHRINK = 3                          # shipping prior strength (in posts)

# aura weights (no raw follower count, no account-age growth term)
W_MED_ENG = 0.4375      # log median engagement per post
W_ENG_RATE = 0.3125     # engagement rate vs followers
W_LISTED = 0.125        # listed count per year on x
W_FF = 0.125            # log follower/following ratio


def zscores(vals):
    m = st.mean(vals)
    sd = st.pstdev(vals) or 1.0
    return [(v - m) / sd for v in vals]


def percentiles(vals):
    """average-rank percentile in [0, 1]"""
    n = len(vals)
    out = []
    for v in vals:
        lo = sum(1 for x in vals if x < v)
        eq = sum(1 for x in vals if x == v)
        out.append((lo + (eq - 1) / 2) / (n - 1) if n > 1 else 0.5)
    return out


def load():
    profiles = {r["handle"]: r for r in csv.DictReader(open(DATA / "profiles.csv", encoding="utf-8"))}
    counts = {r["handle"]: r for r in csv.DictReader(open(DATA / "shipping_counts.csv", encoding="utf-8"))}
    return profiles, counts


def score(profiles, counts):
    rows = []
    for h, p in profiles.items():
        c = counts[h]
        created = date.fromisoformat(p["account_created"][:10])
        age = max((AS_OF - created).days / 365.25, 0.25)
        rows.append(dict(
            handle=h,
            followers=int(p["followers"]),
            following=int(p["following"]),
            listed=int(p["listed"]),
            age_years=age,
            median_engagement=(float if "." in c["median_engagement"] else int)(c["median_engagement"]),   # median over the 10 most recent original posts
            posts_for_shipping=int(c["posts_considered"]),
            shipping_posts=int(c["shipping"]),
        ))

    f_med = zscores([math.log10(r["median_engagement"] + 1) for r in rows])
    f_rate = zscores([math.log10((r["median_engagement"] + 1) / (r["followers"] + 1) * 1000) for r in rows])
    f_listed = zscores([math.log10(r["listed"] / r["age_years"] + 1) for r in rows])
    f_ff = zscores([math.log10((r["followers"] + 1) / (r["following"] + 1)) for r in rows])
    for i, r in enumerate(rows):
        r["aura_raw"] = W_MED_ENG * f_med[i] + W_ENG_RATE * f_rate[i] + W_LISTED * f_listed[i] + W_FF * f_ff[i]

    # shipping share, shrunk toward the group mean so 2 posts can't score 100%
    group_mean = sum(r["shipping_posts"] for r in rows) / sum(r["posts_for_shipping"] for r in rows)
    for r in rows:
        r["shipping_raw"] = (r["shipping_posts"] + SHRINK * group_mean) / (r["posts_for_shipping"] + SHRINK)

    pa = percentiles([r["aura_raw"] for r in rows])
    ps_ = percentiles([r["shipping_raw"] for r in rows])
    for i, r in enumerate(rows):
        r["aura"] = round(pa[i] * 100)
        r["shipping"] = round(ps_[i] * 100)
        top, right = r["aura"] >= 50, r["shipping"] >= 50
        r["quadrant"] = {(1, 1): "lords of london tech", (1, 0): "all yap",
                         (0, 1): "silent killer", (0, 0): "loading…"}[(top, right)]
    return sorted(rows, key=lambda r: -r["aura_raw"])


def main():
    profiles, counts = load()
    rows = score(profiles, counts)
    cols = ["handle", "aura", "shipping", "quadrant", "median_engagement", "followers", "following",
            "listed", "age_years", "shipping_posts", "posts_for_shipping", "aura_raw", "shipping_raw"]
    with open(DATA / "scores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            out = {c: r[c] for c in cols}
            for c in ("age_years", "aura_raw", "shipping_raw"):
                out[c] = round(out[c], 4)
            w.writerow(out)
    for r in rows:
        print(f"{r['handle']:16} aura {r['aura']:3}  shipping {r['shipping']:3}  {r['quadrant']}")


if __name__ == "__main__":
    main()
