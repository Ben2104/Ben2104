"""Render the Midnight Arcade skyline from the signed-out GitHub contribution calendar."""

import re
import sys
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from itertools import groupby
from math import sqrt
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tips = {}
        self.heading = []
        self.target = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a:
            key = a["id"]
            if key in self.cells:
                raise ValueError("Duplicate calendar cell")
            self.cells[key] = (date.fromisoformat(a["data-date"]), int(a["data-level"]))
        if tag == "h2":
            self.heading.append("")
            self.target = tag
        if tag == "tool-tip":
            self.target = a.get("for")
            if self.target in self.tips:
                raise ValueError("Duplicate calendar tooltip")
            self.tips[self.target] = ""

    def handle_data(self, data):
        if self.target == "h2":
            self.heading[-1] += data
        elif self.target in self.tips:
            self.tips[self.target] += data

    def handle_endtag(self, tag):
        if tag in ("h2", "tool-tip"):
            self.target = None

    def activity(self, end):
        values = {}
        for key, (day, level) in self.cells.items():
            if day.year != end.year:
                continue
            label = self.tips.get(key, "").strip()
            match = re.fullmatch(
                r"(No|[\d,]+) contributions? on (\w+) (\d+)(?:st|nd|rd|th)\.", label
            )
            if (
                not match
                or match[2] != day.strftime("%B")
                or int(match[3]) != day.day
                or day in values
                or not 0 <= level <= 4
            ):
                raise ValueError(f"Invalid calendar entry for {day}")
            values[day] = (int(match[1].replace(",", "").replace("No", "0")), level)
        start = end.replace(month=1, day=1)
        annual = f"{sum(count for count, _ in values.values()):,} contributions in {end.year}"
        headings = [
            " ".join(h.split())
            .replace("No contributions in", "0 contributions in")
            .replace(" contribution in", " contributions in")
            for h in self.heading
        ]
        if annual not in headings:
            raise ValueError("Daily sum disagrees with public calendar heading")
        return [
            values[start + timedelta(days=i)] for i in range((end - start).days + 1)
        ]


def save(frames, name, delays, accents):
    rgb = [n for accent in accents for n in bytes.fromhex(accent.lstrip("#"))]
    colors = 255 - len(accents)
    base = frames[-1].quantize(colors=colors).getpalette()[: colors * 3] + rgb
    table = Image.new("P", (1, 1))
    table.putpalette(base + base[-3:])
    encoded = []
    for frame in frames:
        p = frame.quantize(palette=table, dither=Image.Dither.NONE)
        if 255 in p.getdata():
            p = p.point([*range(255), 254])
        encoded.append(p)
    frames[-1].save((ROOT / "assets") / f"{name}.png", optimize=True)
    encoded[0].save(
        (ROOT / "assets") / f"{name}.gif",
        save_all=True,
        append_images=encoded[1:],
        duration=delays,
        optimize=True,
        transparency=255,
        disposal=1,
    )


def render(end, activity):
    counts = [count for count, _ in activity]
    start = end.replace(month=1, day=1)
    W, H = 1020, 500
    bg = "#141224"
    font_path = next(
        path
        for path in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        )
        if Path(path).is_file()
    )
    fonts = {size: ImageFont.truetype(font_path, size) for size in (15, 16, 17, 19, 29)}
    colors = [
        ("#312940", "#221b31", "#171522"),
        ("#614f9b", "#473678", "#332759"),
        ("#8773e4", "#5f4ab4", "#403680"),
        ("#72d5f6", "#4381c3", "#4e5093"),
        ("#ffb4ef", "#bb62ce", "#754498"),
    ]
    accent = "#e6dcfa"
    muted = "#b7a9cc"
    total = sum(counts)
    best_count = max(counts)
    best_day = start + timedelta(days=counts.index(best_count))
    streaks = [
        len(list(run)) for key, run in groupby(counts, key=lambda n: n > 0) if key
    ]
    last_streak = next(
        (index for index, count in enumerate(reversed(counts)) if not count),
        len(counts),
    )
    cells = []
    for index, (count, level) in enumerate(activity):
        day = start + timedelta(days=index)
        weekday = (day.weekday() + 1) % 7
        week = ((day - start).days + (start.weekday() + 1) % 7) // 7
        cells.append((week, weekday, count, level))
    cells.sort(key=lambda cell: cell[0] * 5.08 + cell[1] * 7.15)
    last_week = max(cell[0] for cell in cells)

    def skyline(time):
        f = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(f)
        d.rounded_rectangle(
            (0, 0, W - 1, H - 1), radius=15, fill=bg, outline="#48385f", width=2
        )

        def txt(x, y, s, size=19, fill=muted):
            d.text((x, y), s, font=fonts[size], fill=fill)

        def stat(x, y, value, label, detail=None):
            txt(x, y, value, 29, accent)
            txt(x, y + 37, label, 17, accent)
            if detail:
                txt(x, y + 62, detail, 15)

        for w, day, count, level in cells:
            x = 120 + w * 16 + day * (-10.4)
            y = 154 + w * 5.08 + day * 7.15
            p = min(1, max(0, (time - w * 1.43 / max(1, last_week)) / 0.43))
            p = p * p * (3 - 2 * p)
            top, left, right = colors[level if p > 0 else 0]
            height = round(3 + 93 * sqrt(count / max(1, best_count)) * p)
            a = (x, y - height)
            b = (x + 15, y + 4.8 - height)
            c = (x + 5.2, y + 11.1 - height)
            e = (x - 9.8, y + 6.3 - height)
            d.polygon([e, c, (c[0], c[1] + height), (e[0], e[1] + height)], fill=left)
            d.polygon([b, c, (c[0], c[1] + height), (b[0], b[1] + height)], fill=right)
            d.polygon([a, b, c, e], fill=top)
        txt(638, 28, "CONTRIBUTIONS", 19, accent)
        d.rounded_rectangle(
            (620, 58, 984, 173), radius=10, fill="#1c1831", outline="#544378"
        )
        stat(638, 72, f"{total:,}", "Total", f"{total / len(counts):.1f} / day")
        stat(
            812,
            72,
            f"{best_count}",
            "Best day",
            best_day.strftime("%b %d") if best_count else "No activity",
        )
        txt(35, 326, "STREAKS", 19, accent)
        d.rounded_rectangle(
            (34, 355, 359, 445), radius=10, fill="#1c1831", outline="#544378"
        )
        stat(51, 364, day_count(max(streaks, default=0)), "Longest")
        stat(204, 364, day_count(last_streak), end.strftime("Ending %b %d"))
        txt(736, 464, "Less", 16)
        for i, (top, _, _) in enumerate(colors):
            x = 791 + 22 * i
            d.rounded_rectangle((x, 470, x + 14, 484), radius=2, fill=top)
        txt(911, 464, "More", 16)
        return f

    frames = [skyline(i * 0.06) for i in range(35)]
    save(
        frames,
        "night-skyline",
        [60] * 34 + [2350],
        [x for group in colors for x in group] + [bg, accent, muted],
    )
    return best_count, best_day, max(streaks, default=0), last_streak


def day_count(days):
    return f"{days} day" if days == 1 else f"{days} days"


def main(owner):
    if not re.fullmatch(r"[A-Za-z0-9-]+", owner):
        raise ValueError("Invalid GitHub username")

    # Use the last completed local day so the published snapshot is stable.
    end = datetime.now(ZoneInfo("America/Los_Angeles")).date() - timedelta(days=1)
    start = end.replace(month=1, day=1)
    url = f"https://github.com/users/{owner}/contributions?from={start}&to={end}"
    parser = Calendar()
    with urlopen(
        Request(url, headers={"Accept-Language": "en-US"}), timeout=30
    ) as response:
        parser.feed(response.read().decode())
    parser.close()
    activity = parser.activity(end)
    counts = [count for count, _ in activity]

    readme = ROOT / "README.md"
    current = readme.read_text()
    region = re.compile(r"<!-- skyline:start -->.*?<!-- skyline:end -->", re.S)
    if len(region.findall(current)) != 1:
        raise ValueError("Missing or ambiguous skyline markers")

    best, best_day, longest, ending = render(end, activity)
    best_text = (
        f" Best day: {best_day:%B} {best_day.day}, with {best} contributions."
        if best
        else ""
    )
    alt = (
        "Isometric GitHub contribution calendar. Taller columns mark busier days."
        f"{best_text} Longest streak: {day_count(longest)}."
        f" Streak ending {end:%B} {end.day}: {day_count(ending)}."
    )
    block = f'''<!-- skyline:start -->
**{sum(counts):,} contributions · {sum(n > 0 for n in counts)} active days**

Jan 1–{end:%b} {end.day}, {end.year} · Taller blocks mark busier days

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="./assets/night-skyline.gif">
  <img src="./assets/night-skyline.png" alt="{alt}" width="100%">
</picture>

[Public GitHub activity]({url})
<!-- skyline:end -->'''
    readme.write_text(region.sub(lambda _: block, current))


if __name__ == "__main__":
    main(sys.argv[1])
