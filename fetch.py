"""optional: re-pull public profiles + original posts from the x api.

needs an x api bearer token in the X_BEARER_TOKEN env var (never commit it).

step 1, pull:

    export X_BEARER_TOKEN=...
    python3 fetch.py

refreshes data/profiles.csv. raw posts go OUTSIDE the repo (default
../most-aura-private/posts_raw.csv, override with POSTS_OUT) so they never get
committed. "original" = not a retweet, and not a reply to someone else
(replies to your own thread count).

step 2, label: open posts_raw.csv and fill the empty `label` column with
shipping or yapping for every row.

step 3, aggregate:

    python3 fetch.py aggregate

reads the labelled file and writes per-person totals (posts_considered,
shipping, yapping, aura_posts, median_engagement, engagement_rate_pct) next to
it as shipping_counts.csv. copy that over data/shipping_counts.csv, then run
score.py and render.py.
"""
import csv
import os
import statistics as st
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
API = "https://api.x.com/2"
POSTS_OUT = Path(os.environ.get("POSTS_OUT", ROOT.parent / "most-aura-private" / "posts_raw.csv"))
START, END = "2026-10-01T00:00:00Z", "2026-11-30T23:59:59Z"
AURA_POSTS = 10


def get(path, params, token):
    import requests
    for _ in range(5):
        r = requests.get(f"{API}{path}", params=params, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        if r.status_code == 429:
            time.sleep(60)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("rate limited too many times")


def pull():
    token = os.environ.get("X_BEARER_TOKEN")
    if not token:
        sys.exit("set X_BEARER_TOKEN first")
    old = {r["handle"]: r for r in csv.DictReader(open(DATA / "profiles.csv", encoding="utf-8"))}
    handles = list(old)
    users = []
    for i in range(0, len(handles), 100):
        d = get("/users/by", {"usernames": ",".join(handles[i:i + 100]),
                              "user.fields": "created_at,public_metrics"}, token)
        users += d.get("data", [])
    with open(DATA / "profiles.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["handle", "name", "followers", "following", "listed", "account_created", "event_organiser"])
        for u in users:
            m = u["public_metrics"]
            w.writerow([u["username"], u["name"], m["followers_count"], m["following_count"], m["listed_count"],
                        u["created_at"][:10], old.get(u["username"], {}).get("event_organiser", "no")])
    POSTS_OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(POSTS_OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["handle", "followers", "post_id", "date", "engagement", "label", "text"])
        for u in users:
            n = 20 if old.get(u["username"], {}).get("event_organiser") == "yes" else AURA_POSTS
            d = get(f"/users/{u['id']}/tweets", {"max_results": 100, "exclude": "retweets",
                                                  "start_time": START, "end_time": END,
                                                  "tweet.fields": "created_at,public_metrics,in_reply_to_user_id"},
                    token)
            own = [t for t in d.get("data", []) if t.get("in_reply_to_user_id") in (None, u["id"])]
            for t in own[:n]:
                m = t["public_metrics"]
                eng = m["like_count"] + m["retweet_count"] + m["reply_count"] + m["quote_count"]
                w.writerow([u["username"], u["public_metrics"]["followers_count"], t["id"], t["created_at"][:10],
                            eng, "", t["text"].replace("\n", " ")])
    print(f"done. raw posts in {POSTS_OUT} (outside the repo). fill in `label`, then: python3 fetch.py aggregate")


def aggregate():
    rows = list(csv.DictReader(open(POSTS_OUT, encoding="utf-8")))
    missing = [r["post_id"] for r in rows if r["label"] not in ("shipping", "yapping")]
    if missing:
        sys.exit(f"{len(missing)} posts still need a label (shipping/yapping)")
    by = {}
    for r in rows:
        by.setdefault(r["handle"], []).append(r)
    out = POSTS_OUT.parent / "shipping_counts.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["handle", "posts_considered", "shipping", "yapping", "aura_posts",
                    "median_engagement", "engagement_rate_pct"])
        for h in sorted(by, key=str.lower):
            ps = sorted(by[h], key=lambda r: (r["date"], r["post_id"]), reverse=True)
            recent = [int(r["engagement"]) for r in ps[:AURA_POSTS]]
            med = st.median(recent)
            s = sum(r["label"] == "shipping" for r in ps)
            w.writerow([h, len(ps), s, len(ps) - s, len(recent), med,
                        round(med / max(int(ps[0]["followers"]), 1) * 100, 3)])
    print(f"wrote {out}. copy it to data/shipping_counts.csv, then python3 score.py && python3 render.py")


if __name__ == "__main__":
    aggregate() if sys.argv[1:] == ["aggregate"] else pull()
