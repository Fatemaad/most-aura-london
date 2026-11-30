# most aura in london tech

![chart](chart.png)

## what this is

a quadrant chart of 26 people in the early-stage london tech scene. up is aura, down is negative aura. right is shipping, left is yapping. everything on it comes from public x data and the code in this repo, so you can check exactly why you landed where you did.

the four corners:

- top right: lords of london tech
- top left: all yap
- bottom right: silent killer
- bottom left: loading…

## data

- public x profiles (followers, following, listed count, account creation date): `data/profiles.csv`
- original posts from 1 oct to 30 nov 2026 (no retweets, no replies to other people; threads you reply to yourself count), pulled via the x api
- the posts themselves are not in this repo. only per-person totals are: `data/shipping_counts.csv` has posts considered, shipping count, yapping count, median engagement per post (likes + reposts + replies + quotes, last 10 posts) and engagement rate
- final scores: `data/scores.csv`

people with zero original posts in the window are left off, since they could only be placed by a default rule.

## aura

aura is a percentile within this group, built from four parts:

| weight | part |
|---|---|
| 43.75% | log median engagement per post (last 10 original posts) |
| 31.25% | engagement rate vs followers (median engagement per post / followers, log) |
| 12.5% | listed count per year on x |
| 12.5% | log follower/following ratio |

each part is z-scored within the group, weighted, summed, then turned into a 0 to 100 percentile. raw follower count is not used, and neither is account age on its own, so a big or old account doesn't win just for being big or old.

**engagement per post** = likes + reposts + replies + quotes on one post. we take the median across a person's last 10 original posts, so one viral post doesn't carry them.

**engagement rate** = that median engagement per post divided by the person's follower count. it shows how much of their audience actually reacts, so a 2k account getting 50 per post beats a 20k account getting 50 per post.

## shipping

a post is **shipping** if it's about something the person made or ran:

- their own launches, demos, product updates, build logs, milestones
- events, hackathons, demo nights or meetups they host or run (announcements, sign-ups, recaps, winners)

everything else is **yapping**: takes, jokes, quotes, news commentary, personal updates, and promoting events someone else runs.

- window: last 10 original posts, or last 20 for event organisers (marked in `data/profiles.csv`), since 1 oct
- shipping score = shipping posts / posts, shrunk toward the group mean (prior worth 3 posts) so someone with 2 posts can't hit 100%
- then turned into a percentile within the group

in `data/shipping_counts.csv`:

- **posts considered** = original posts in the window that were labelled (up to 10, or 20 for organisers)
- **shipping count** = how many of those were shipping
- **yapping count** = how many of those were yapping. shipping count + yapping count = posts considered

the centre of each axis is the group median, so half the people are on each side.

## known limitations

- post labels are a judgement call, and the per-post labels aren't published here. if you think one of yours was called wrong, see below
- the window is small (two months, 10 to 20 posts each), so one viral post or one quiet month moves people a lot
- it's group-relative. adding or removing people shifts everyone's percentile
- x engagement is a noisy proxy for aura, and plenty of real shipping never gets posted. but if you're shipping in silence... no one knows

## think you're misplaced?

open an issue or dm [@fatemallk](https://x.com/fatemallk) with the post and we'll rerun.

please don't unfollow me, the formula did this not me. i still want to be invited to your birthday

## how to rerun

scoring runs from the committed data, no api keys needed:

```
pip install -r requirements.txt   # tested on Pillow 13
python3 score.py && python3 render.py
```

that rewrites `data/scores.csv` and `chart.png`. to see what a relabel would do, change someone's counts in `data/shipping_counts.csv` and rerun.

to pull fresh data (optional), you need your own x api bearer token:

```
export X_BEARER_TOKEN=your_token
python3 fetch.py
```

`fetch.py` refreshes `data/profiles.csv` and writes raw posts outside the repo (`../most-aura-private/posts_raw.csv`, or set `POSTS_OUT`). it keeps original posts only: no retweets, no replies to other people, but replies to your own thread count. labels are human, so fill in the `label` column privately, then:

```
python3 fetch.py aggregate
```

that recomputes every column of the per-person totals from the labelled posts, including `aura_posts` and `median_engagement` (not just the shipping counts), and writes them next to the raw file as `shipping_counts.csv`. copy it over `data/shipping_counts.csv` and rerun score.py and render.py.

## credits and licence

mit covers the code only. the avatars, names and x stats belong to the people on the chart and are not mit licensed. if you're on here and want to be removed, open an issue or dm [@fatemallk](https://x.com/fatemallk).

chart font is [inter](https://github.com/rsms/inter) (sil open font license, see `fonts/OFL.txt`).
