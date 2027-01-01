"""Renders a benchmark comparison as a static SVG card in the colors of Ante's playground (antelang.org/playground).

Usage: python3 chart.py <data.json> <out.svg>

data.json:
  { "title": [["effect", "keyword"], [" Handlers", "type"]],
    "subtitle": "...",                   # optional
    "footnote": ["...", ...],            # optional
    "highlight": "Ante",
    "order": "mean",                     # optional: the others by geometric mean instead of as listed
    "systems": ["Ante", "Koka", ...],
    "benchmarks": [{"name": "countdown", "times": {"Ante": 12.3, ...},   # times in ms
                    "note": "...",                                    # optional, replaces the ratio
                    "missing": {"Effekt": "not implemented"},         # optional row text
                    "in_mean": true}, ...],                           # optional, default true
    # All optional:
    "baseline": "Rust Vec",              # the geometric means are relative to this system, default: the highlight
    "groups": [{"label": "Mutable", "systems": [...]}, ...],   # a legend; up to three groups, each with its own
                                         # bar colour. A group of just the highlight only adds its legend entry.
                                         # The first group's red is the highlight's, so use "emphasis" with groups
    "emphasis": ["Ante Seq", ...],       # names written like the highlight's, their bars keep the group's colour
    "summary": false,                    # leave out the geometric means
    "unit": "bytes",                     # "times" hold bytes of memory rather than milliseconds
    "clip_outliers": 2,                  # cut a panel's longest bars short while each is more than this many
                                         # times the next, at most a quarter of the bars
    "label_width": 100 }                 # pixels for the system names, default 78

"highlight" may be left out when "baseline" is given: no system is highlighted then.
A system with no time in any benchmark is left out of the chart.
"""
import json, math, sys
from html import escape

# The playground's syntax highlighting colors
SYNTAX = {
    'keyword': '#FF4D6D', 'type': '#B983FF', 'comment': '#999999', 'number': '#4DA3FF',
    'operator': '#FF5C8A', 'function': '#8FC6F6', 'variable': '#E6E1FF',
}
SURFACE = '#181818'
BORDER = '#2a2a2a'
GRID = '#262626'
TEXT = '#E6E1FF'
TEXT_2 = '#999999'
TEXT_3 = '#5a5a5a'
HIGHLIGHT = SYNTAX['keyword']
OTHER = '#3d3a4a'
# The playground's type purple and number blue, shifted so colorblind readers tell them and HIGHLIGHT apart on SURFACE
PURPLE = '#9a5cf0'
BLUE = '#2ba8e8'
GROUP_COLOURS = [HIGHLIGHT, PURPLE, BLUE]

MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

WIDTH = 880
PAD = 36
COLS = 2
COL_GAP = 40
ROW_H = 22
BAR_H = 12
LABEL_W = 78
VALUE_W = 62


def fmt_ms(ms):
    if ms >= 1000:
        return f'{ms / 1000:.2f} s'
    if ms >= 100:
        return f'{ms:.0f} ms'
    if ms >= 10:
        return f'{ms:.1f} ms'
    return f'{ms:.2f} ms'


def fmt_bytes(n):
    mb = n / 2 ** 20
    if mb >= 1024:
        return f'{mb / 1024:.2f} GB'
    if mb >= 100:
        return f'{mb:.0f} MB'
    return f'{mb:.1f} MB'


def fmt_ratio(r):
    if r < 2:
        return f'{r:.2f}×'
    return f'{r:.1f}×' if r < 10 else f'{r:.0f}×'


def text(x, y, s, size=12, fill=TEXT, family=SANS, weight=400, anchor='start', style=''):
    extra = f' font-style="{style}"' if style else ''
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{escape(s)}</text>')


def bar(x, y, w, h, fill):
    """A bar square at the baseline with a rounded data end."""
    r = min(4, h / 2, w)
    if w <= 0:
        return ''
    return (f'<path d="M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} '
            f'a{r},{r} 0 0 1 {-r},{r} h{-(w - r):.1f} z" fill="{fill}"/>')


def cut_bar(x, y, w, h, fill):
    """A bar cut short: two slanted gaps break it in the middle."""
    slant, gap, sliver = 6, 7, 4
    left = w / 2 - gap - sliver / 2
    right = x + w / 2 + sliver / 2 + gap
    r = min(4, h / 2)
    end = x + w - right - r
    return (f'<path d="M{x:.1f},{y:.1f} h{left + slant:.1f} l{-slant},{h} h{-left:.1f} z" fill="{fill}"/>'
            f'<path d="M{x + left + gap + slant:.1f},{y:.1f} h{sliver} l{-slant},{h} h{-sliver} z" fill="{fill}"/>'
            f'<path d="M{right + slant:.1f},{y:.1f} h{end - slant:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} '
            f'a{r},{r} 0 0 1 {-r},{r} h{-end:.1f} z" fill="{fill}"/>')


def axis_max(times, ratio):
    """The longest time a panel draws to scale. Longer ones are outliers, drawn cut short."""
    times = sorted(times)
    last = len(times) - 1
    if ratio:
        while last > 0 and len(times) - last <= len(times) // 4 and times[last] > ratio * times[last - 1]:
            last -= 1
    return times[last]


def bar_colour(data, system):
    if system == data.get('highlight'):
        return HIGHLIGHT
    # A group of only the highlight is there for its legend entry and takes no colour
    groups = [g for g in data.get('groups', []) if g['systems'] != [data.get('highlight')]]
    for i, group in enumerate(groups):
        if system in group['systems']:
            return GROUP_COLOURS[i]
    return OTHER


def panel(x, y, w, bench, data):
    systems, highlight, label_w = data['systems'], data.get('highlight'), data.get('label_width', LABEL_W)
    out = []
    times = bench['times']
    present = [s for s in systems if s in times]
    longest = axis_max([times[s] for s in present], data.get('clip_outliers'))
    out.append(text(x, y + 14, bench['name'], 14, SYNTAX['function'], MONO, 600))

    base = times.get(highlight)
    others = [times[s] for s in present if s != highlight]
    if 'note' in bench:
        out.append(text(x + w, y + 14, bench['note'], 11, TEXT_2, SANS, 400, 'end'))
    elif base is not None and others:
        best_other = min(others)
        if abs(best_other / base - 1) < 0.02:
            note, colour = 'tied with fastest', TEXT_2
        elif best_other >= base:
            note, colour = f'{fmt_ratio(best_other / base)} faster than next best', TEXT_2
        else:
            note, colour = f'{fmt_ratio(base / best_other)} slower than best', TEXT_3
        out.append(text(x + w, y + 14, note, 11, colour, SANS, 400, 'end'))

    bar_x = x + label_w
    bar_max = w - label_w - VALUE_W
    # Bars drawn to scale stop short of a cut one
    scaled_max = bar_max - 28 if any(times[s] > longest for s in present) else bar_max
    out.append(f'<line x1="{bar_x}" y1="{y + 26}" x2="{bar_x}" y2="{y + 30 + ROW_H * len(systems)}" '
               f'stroke="{GRID}" stroke-width="1"/>')
    for i, s in enumerate(systems):
        ry = y + 28 + i * ROW_H
        mid = ry + ROW_H / 2
        is_hl = s == highlight or s in data.get('emphasis', [])
        if s not in times:
            out.append(text(x, mid + 4, s, 12, TEXT_3, MONO))
            reason = bench.get('missing', {}).get(s, 'not implemented')
            out.append(text(bar_x + 8, mid + 4, reason, 11, TEXT_3, SANS, style='italic'))
            continue
        t = times[s]
        bw = bar_max if t > longest else max(2.0, scaled_max * t / longest)
        out.append(text(x, mid + 4, s, 12, TEXT if is_hl else TEXT_2, MONO, 600 if is_hl else 400))
        draw = cut_bar if t > longest else bar
        out.append(draw(bar_x, mid - BAR_H / 2, bw, BAR_H, bar_colour(data, s)))
        fmt = fmt_bytes if data.get('unit') == 'bytes' else fmt_ms
        out.append(text(bar_x + bw + 6, mid + 4, fmt(t), 11, TEXT if is_hl else TEXT_2, SANS,
                        600 if is_hl else 400))
    return out, 28 + ROW_H * len(systems) + 6


def geometric_means(data):
    """Each system's geometric mean time relative to the baseline, over benchmarks both implement."""
    benches = [b for b in data['benchmarks'] if b.get('in_mean', True)]
    baseline = data.get('baseline', data.get('highlight'))
    rows = []
    for s in data['systems']:
        ratios = [b['times'][s] / b['times'][baseline] for b in benches
                  if s in b['times'] and baseline in b['times']]
        # None for a system which shares no benchmark with the baseline
        mean = math.exp(sum(map(math.log, ratios)) / len(ratios)) if ratios else None
        rows.append((s, mean, len(ratios)))
    return rows, len(benches)


def summary(x, y, w, data):
    rows, total = geometric_means(data)
    rows = [row for row in rows if row[2]]
    hl = data.get('highlight')
    baseline = data.get('baseline', hl)
    out = [text(x, y + 14, f'Geometric mean time relative to {baseline}', 14, TEXT, SANS, 600)]
    longest = max(r for _, r, _ in rows)
    label_w = data.get('label_width', LABEL_W)
    bar_x = x + label_w
    bar_max = w - label_w - 150
    row_h = 26
    for i, (s, r, n) in enumerate(rows):
        mid = y + 30 + i * row_h + row_h / 2
        is_hl = s == hl or s in data.get('emphasis', [])
        bw = max(2.0, bar_max * r / longest)
        out.append(text(x, mid + 4, s, 13, TEXT if is_hl else TEXT_2, MONO, 600 if is_hl else 400))
        out.append(bar(bar_x, mid - 7, bw, 14, bar_colour(data, s)))
        label = '1.0×' if s == baseline else f'{r:.2f}×'
        out.append(text(bar_x + bw + 8, mid + 4, label, 12, TEXT if is_hl else TEXT_2, SANS, 600))
        if n < total:
            out.append(text(bar_x + bw + 52, mid + 4, f'({n} of {total} benchmarks)', 11, TEXT_3, SANS))
    ref_x = bar_x + bar_max / longest
    out.insert(0, f'<line x1="{ref_x:.1f}" y1="{y + 30}" x2="{ref_x:.1f}" y2="{y + 30 + row_h * len(rows)}" '
                  f'stroke="{TEXT_3}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    return out, 30 + row_h * len(rows)


def legend(x, y, data):
    """One swatch per group, coloured like the group's bars, and a key for bars cut short."""
    out = []
    for group in data.get('groups', []):
        out.append(f'<rect x="{x:.1f}" y="{y - 9:.1f}" width="10" height="10" rx="2" '
                   f'fill="{bar_colour(data, group["systems"][0])}"/>')
        out.append(text(x + 16, y, group['label'], 12, TEXT_2))
        x += 16 + len(group['label']) * 5.7 + 24
    if has_cut_bars(data):
        out.append(cut_bar(x, y - 9, 52, 10, TEXT_2))
        out.append(text(x + 58, y, 'cut short, longer than shown', 12, TEXT_2))
    return out


def has_cut_bars(data):
    ratio = data.get('clip_outliers')
    return any(max(b['times'].values()) > axis_max(b['times'].values(), ratio) for b in data['benchmarks'])


def render(data):
    systems = [s for s in data['systems'] if any(s in b['times'] for b in data['benchmarks'])]
    data = {**data, 'systems': systems}
    if data.get('order') == 'mean':
        # The highlight stays first, then the others from fastest to slowest, those without a mean last
        means = {s: r for s, r, _ in geometric_means(data)[0]}
        hl = data.get('highlight')
        others = sorted((s for s in systems if s != hl), key=lambda s: math.inf if means[s] is None else means[s])
        data = {**data, 'systems': [*([hl] if hl in systems else []), *others]}
    body = []
    y = PAD + 22
    title_x = PAD
    for part, kind in data['title']:
        body.append(text(title_x, y, part, 24, SYNTAX[kind], MONO, 700).replace('<text', '<text xml:space="preserve"'))
        title_x += len(part) * 14.5
    if 'subtitle' in data:
        y += 26
        body.append(text(PAD, y, data['subtitle'], 13, TEXT_2))
    if 'groups' in data or has_cut_bars(data):
        y += 26
        body += legend(PAD, y, data)
    y += 28

    inner = WIDTH - 2 * PAD
    # The means are relative to the baseline, so there are none to show without it
    if data.get('summary', True) and data.get('baseline', data.get('highlight')) in systems:
        s, h = summary(PAD, y, inner, data)
        body += s
        y += h + 26
        body.append(f'<line x1="{PAD}" y1="{y}" x2="{WIDTH - PAD}" y2="{y}" stroke="{BORDER}" stroke-width="1"/>')
        y += 22

    col_w = (inner - COL_GAP * (COLS - 1)) / COLS
    benches = data['benchmarks']
    for row in range(0, len(benches), COLS):
        heights = []
        for c, bench in enumerate(benches[row:row + COLS]):
            p, h = panel(PAD + c * (col_w + COL_GAP), y, col_w, bench, data)
            body += p
            heights.append(h)
        y += max(heights) + 18

    y += 4
    for line in data.get('footnote', []):
        body.append(text(PAD, y + 10, line, 11, TEXT_3))
        y += 16
    height = y + PAD - 12

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height:.0f}" '
            f'viewBox="0 0 {WIDTH} {height:.0f}" role="img" aria-label="{escape(data["aria"])}">\n'
            f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1:.0f}" rx="14" fill="{SURFACE}" stroke="{BORDER}"/>\n'
            + '\n'.join(body) + '\n</svg>\n')


if __name__ == '__main__':
    with open(sys.argv[1]) as f:
        data = json.load(f)
    with open(sys.argv[2], 'w') as f:
        f.write(render(data))
