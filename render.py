"""draw chart.png from data/scores.csv and avatars/. run score.py first."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "fonts" / "Inter-Variable.ttf"
W = H = 1600
S = 2  # supersample
INK, AX, NOTE = (17, 17, 17), (40, 40, 40), (165, 165, 165)
TITLE = ["most aura", "in london tech"]
FOOTNOTE = (
    "method: aura = percentile of 43.75% log median engagement/post + 31.25% engagement rate (vs followers) "
    "+ 12.5% listed per year + 12.5% log follower/following (no follower-count or account-age term). "
    "shipping = share of last ≤10 original posts (≤20 for event organisers; 1 Oct–30 Nov 2026) about their own "
    "launches, demos, product updates, build logs, milestones, or events they host, shrunk toward the group mean "
    "for thin data. centre = group median."
)


def font(size, weight="Bold"):
    f = ImageFont.truetype(str(FONT), size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def avatar(handle, d):
    path = next((ROOT / "avatars").glob(f"{handle}.*"))
    im = Image.open(path).convert("RGB")
    s = min(im.size)
    l, t = (im.width - s) // 2, (im.height - s) // 2
    im = im.crop((l, t, l + s, t + s)).resize((d, d), Image.LANCZOS)
    m = Image.new("L", (d, d), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
    return im, m


def layout(rows, cx, cy):
    """place each avatar at its score, then nudge apart so nothing overlaps.
    blocks never cross an axis, so quadrants stay honest."""
    x0, x1, y0, y1 = 90, 1510, 110, 1440
    D, LH = 62, 22
    bw, bh = 134, D + LH + 10
    tgt = {r["handle"]: [x0 + (x1 - x0) * r["shipping"] / 100, y1 - (y1 - y0) * r["aura"] / 100] for r in rows}
    pos = {h: list(v) for h, v in tgt.items()}
    blocked = [(0, 0, 500, 200)]  # title
    hs = list(pos)
    for _ in range(3000):
        moved = False
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                a, b = pos[hs[i]], pos[hs[j]]
                dx, dy = b[0] - a[0], b[1] - a[1]
                ox, oy = bw - abs(dx), bh - abs(dy)
                if ox > 0 and oy > 0:
                    moved = True
                    if ox / bw < oy / bh:
                        sg = 1 if dx >= 0 else -1
                        a[0] -= sg * ox / 2; b[0] += sg * ox / 2
                    else:
                        sg = 1 if dy >= 0 else -1
                        a[1] -= sg * oy / 2; b[1] += sg * oy / 2
        for h, p in pos.items():
            t = tgt[h]
            if abs(p[0] - cx) < bw / 2 + 14:
                p[0] = cx + (1 if t[0] >= cx else -1) * (bw / 2 + 14); moved = True
            if abs(p[1] - cy) < bh / 2 + 16:
                p[1] = cy + (1 if t[1] >= cy else -1) * (bh / 2 + 16); moved = True
            for (_, _, bx1, by1) in blocked:
                if p[0] - bw / 2 < bx1 and p[1] - bh / 2 < by1:
                    p[1] = by1 + bh / 2; moved = True
            p[0] += (t[0] - p[0]) * 0.01
            p[1] += (t[1] - p[1]) * 0.01
            p[0] = min(max(p[0], bw / 2 + 10), W - bw / 2 - 10)
            p[1] = min(max(p[1], bh / 2 + 60), 1470 - bh / 2)
        if not moved:
            break
    return pos, D, LH


def render(out=ROOT / "chart.png"):
    rows = list(csv.DictReader(open(ROOT / "data" / "scores.csv", encoding="utf-8")))
    for r in rows:
        r["aura"], r["shipping"] = int(r["aura"]), int(r["shipping"])
    img = Image.new("RGB", (W * S, H * S), "white")
    dr = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    top, bot, left, right = 70, 1490, 190, 1410
    lw = 3 * S
    dr.line([(cx * S, top * S), (cx * S, bot * S)], fill=AX, width=lw)
    dr.line([(left * S, cy * S), (right * S, cy * S)], fill=AX, width=lw)
    a = 18
    for (x, y, dx, dy) in [(cx, top, 0, -1), (cx, bot, 0, 1), (left, cy, -1, 0), (right, cy, 1, 0)]:
        if dx == 0:
            pts = [((x - a) * S, (y - dy * a) * S), (x * S, y * S), ((x + a) * S, (y - dy * a) * S)]
        else:
            pts = [((x - dx * a) * S, (y - a) * S), (x * S, y * S), ((x - dx * a) * S, (y + a) * S)]
        dr.line(pts, fill=AX, width=lw, joint="curve")

    def text(t, x, y, f, anchor="mm", fill=INK):
        dr.text((x * S, y * S), t, font=f, fill=fill, anchor=anchor)

    fl = font(30 * S)
    text("aura", cx, 36, fl)
    text("negative aura", cx, 1526, fl)
    text("yapping", left - 12, cy, fl, "rm")
    text("shipping", right + 12, cy, fl, "lm")
    ft = font(66 * S, "ExtraBold")
    for i, t in enumerate(TITLE):
        dr.text((34 * S, (26 + i * 76) * S), t, font=ft, fill=INK)

    pos, D, LH = layout(rows, cx, cy)
    fn = font(17 * S, "SemiBold")
    for r in rows:
        x, y = pos[r["handle"]]
        im, m = avatar(r["handle"], D * S)
        img.paste(im, (int((x - D / 2) * S), int((y - D / 2 - LH / 2) * S)), m)
        text("@" + r["handle"], x, y + D / 2 - LH / 2 + 15, fn)

    ff = font(13 * S, "Medium")
    lines = [""]
    for w in FOOTNOTE.split():
        t = (lines[-1] + " " + w).strip()
        if dr.textlength(t, font=ff) > (W - 120) * S:
            lines.append(w)
        else:
            lines[-1] = t
    for i, l in enumerate(lines):
        dr.text((W / 2 * S, (H - 6 - 16 * (len(lines) - i)) * S), l, font=ff, fill=NOTE, anchor="ma")
    img.resize((W, H), Image.LANCZOS).save(out)
    print(f"wrote {out.name}")


if __name__ == "__main__":
    render()
