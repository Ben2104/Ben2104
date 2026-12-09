"""Render the profile from the signed-out GitHub contribution calendar."""
import re
import sys
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from itertools import accumulate
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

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
        if tag == 'td' and 'data-date' in a:
            key = a['id']
            if key in self.cells:
                raise ValueError('Duplicate calendar cell')
            self.cells[key] = date.fromisoformat(a['data-date'])
        if tag == 'h2':
            self.heading.append('')
            self.target = tag
        if tag == 'tool-tip':
            self.target = a.get('for')
            if self.target in self.tips:
                raise ValueError('Duplicate calendar tooltip')
            self.tips[self.target] = ''

    def handle_data(self, data):
        if self.target == 'h2':
            self.heading[-1] += data
        elif self.target in self.tips:
            self.tips[self.target] += data

    def handle_endtag(self, tag):
        if tag in ('h2', 'tool-tip'):
            self.target = None

    def counts(self, end):
        values = {}
        for key, day in self.cells.items():
            if day.year != end.year:
                continue
            label = self.tips.get(key, '').strip()
            match = re.fullmatch(r'(No|[\d,]+) contributions? on (\w+) (\d+)(?:st|nd|rd|th)\.', label)
            if not match or match[2] != day.strftime('%B') or int(match[3]) != day.day or day in values:
                raise ValueError(f'Invalid calendar entry for {day}')
            values[day] = int(match[1].replace(',', '').replace('No', '0'))
        start = end.replace(month=1, day=1)
        annual = f'{sum(values.values()):,} contributions in {end.year}'
        headings = [' '.join(h.split()).replace('No contributions in', '0 contributions in').replace(' contribution in', ' contributions in') for h in self.heading]
        if annual not in headings:
            raise ValueError('Daily sum disagrees with public calendar heading')
        return [values[start + timedelta(days=i)] for i in range((end-start).days + 1)]


def chart(end, counts):
    total = sum(counts)
    y = lambda n: 44 + 148*n/max(total, 1)
    x = lambda i: 64 + 386*i/len(counts)
    points = 'M64 44 ' + ' '.join(f'L{x(i):.2f} {y(n):.2f}' for i, n in enumerate(accumulate(counts), 1))
    grid = ''
    for level in sorted({0, total//2, total}):
        height = y(level)
        grid += f'<path d="M64 {height}H450" stroke="#336073"/><text x="54" y="{height+5}" text-anchor="end">{level:,}</text>\n'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 233" width="960" height="466">
<title>Cumulative dive depth from January 1 to {end}, finishing at {total:,} metres</title>
<style>text{{font:14px monospace;fill:#b9e4e1}} @media (prefers-reduced-motion:no-preference){{.trace{{stroke-dasharray:1;animation:draw 2.5s ease-out both}} @keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}}}</style>
<defs><linearGradient id="sea" x2="0" y2="1"><stop stop-color="#124759"/><stop offset="1" stop-color="#071827"/></linearGradient></defs>
<rect width="480" height="233" rx="10" fill="url(#sea)"/>
<text x="22" y="24">DEPTH / m</text><text x="450" y="24" text-anchor="end">PACIFIC REEF · {end.year}</text>
{grid}<path d="{points}" class="trace" pathLength="1" fill="none" stroke="#8cebd6" stroke-width="2.5" stroke-linejoin="round"/>
<circle cx="450" cy="{y(total)}" r="4" fill="#ffcf9c"/>
<text x="64" y="219">JAN 01</text><text x="450" y="219" text-anchor="end">{end.strftime('%b %d').upper()}</text>
</svg>
'''


def replace_one(pattern, new, old):
    if len(re.findall(pattern, old, re.S)) != 1:
        raise ValueError(f'Missing or ambiguous template marker {pattern}')
    return re.sub(pattern, lambda _: new, old, flags=re.S)


def main(owner):
    if not re.fullmatch(r'[A-Za-z0-9-]+', owner):
        raise ValueError('Invalid GitHub username')
    end = datetime.now(ZoneInfo('America/Los_Angeles')).date()
    start = end.replace(month=1, day=1)
    url = f'https://github.com/users/{owner}/contributions?from={start}&to={end}'
    parser = Calendar()
    with urlopen(Request(url, headers={'Accept-Language': 'en-US'}), timeout=30) as response:
        parser.feed(response.read().decode())
    parser.close()
    counts = parser.counts(end)
    total, peak = sum(counts), max(counts)
    peak_day = start + timedelta(days=counts.index(peak))
    peak_text = f'{peak:,} on {peak_day:%b %d}' if peak else '0'
    block = f'''<!-- dive:start -->
[Public GitHub contributions]({url}) · January 1 – {end:%B %d, %Y} · 1 contribution = 1 m

**{total:,} m** descended · **{sum(n > 0 for n in counts)}** active days · **Peak day** {peak_text}

![Cumulative descent from zero to {total:,} metres through {end:%B %d, %Y}.](./assets/dive-log.svg)
<!-- dive:end -->'''
    readme = ROOT / 'README.md'
    reef = ROOT / 'assets/profile-reef.svg'
    hero = reef.read_text()
    for key, number in [('depth', total), ('scale', max(1, 2*total))]:
        prefix = f'id="{key}" text-anchor="end">'
        hero = replace_one(prefix + r'[\d,.]+ m', prefix + f'{number:,} m', hero)
    if not total:
        # A zero-depth snapshot sits at the surface of a one-metre scale.
        hero = hero.replace('id="depth" text-anchor="end">0 m', 'id="depth" text-anchor="end">0.5 m')
    hero = replace_one(r'id="depth-pointer" transform="translate\(0 [-\d]+\)"',
                       f'id="depth-pointer" transform="translate(0 {0 if total else -120})"', hero)
    outputs = {readme: replace_one('<!-- dive:start -->.*?<!-- dive:end -->', block, readme.read_text()),
               reef: hero, ROOT / 'assets/dive-log.svg': chart(end, counts)}
    for path, content in outputs.items():
        path.write_text(content)


if __name__ == '__main__':
    main(sys.argv[1])
