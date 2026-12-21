"""Render README cards from the daily profile summary SVGs."""
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "profile-summary-card-output/tokyonight"
PURPLE, ORANGE, MUTED = "#A78BFA", "#EE8F4E", "#9CA3AF"


def stats(root):
    values = [t.text.strip() for t in root.findall(".//{*}text[@x='130']")]
    if len(values) != 5 or not all(values):
        raise ValueError("expected five stats")
    return values


def languages(root):
    names = root.findall(".//{*}text")[1:]
    keys = root.findall(".//{*}rect[@class='gpsc-item']")
    arcs = root.findall(".//{*}g[@class='arc']/{*}path")
    if not 1 <= len(names) == len(keys) == len(arcs) <= 6:
        raise ValueError("unexpected language legend")
    result = []
    for name, key, arc in zip(names, keys, arcs):
        color = key.attrib["fill"]
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError("invalid language color")
        # The clockwise outer arc runs from M to the endpoint of A.
        share = 1
        if len(arcs) > 1:
            outer = arc.attrib["d"].split("L")[0]
            x, y, _, _, _, _, _, u, v = map(float, re.findall(
                r"[-+]?[\d.]+(?:[eE][-+]?\d+)?", outer))
            share = (math.atan2(v, u) - math.atan2(y, x)) % math.tau / math.tau
        result.append((name.text.strip(), color, share))
    if not math.isclose(sum(s for _, _, s in result), 1, abs_tol=.001):
        raise ValueError("incomplete donut")
    return result


def hours(root):
    ticks = []
    for tick in root.findall(".//{*}g[@class='tick']"):
        pos = tick.attrib["transform"]
        if pos.startswith("translate(0,"):
            ticks.append((float(pos[12:-1]), float(tick.findtext("{*}text"))))
    bottom, low = max(ticks)
    top, high = min(ticks)
    scale = (high - low) / (bottom - top)
    counts = [round(float(b.attrib["height"]) * scale)
              for b in root.findall(".//{*}rect[@class='bar']")]
    if len(counts) != 24 or min(counts) < 0:
        raise ValueError("expected 24 hourly counts")
    return counts


def text(x, y, value, size=17, color="#E5E7EB", weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def card(title, body):
    return '\n'.join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="560" height="220" '
        'viewBox="0 0 560 220" font-family="Arial, Liberation Sans, sans-serif">',
        f'<title>{title}</title>',
        '<rect x=".5" y=".5" width="559" height="219" rx="12" fill="#12121B" stroke="#2A2A3B"/>',
        text(24, 36, title, 21, PURPLE, 700), *body, '</svg>', ''])


ROWS = [
    ("Total Stars Earned", "M10 1l2.8 5.8 6.2.9-4.5 4.4 1.1 6.2L10 15.4l-5.6 2.9 1.1-6.2L1 7.7l6.2-.9Z"),
    ("Total Commits (last year)", "M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0M10 5v5l4 2"),
    ("Total PRs", "M4 7v6M4 3a2 2 0 1 0 .01 0M4 13a2 2 0 1 0 .01 0M16 13a2 2 0 1 0 .01 0M16 13V8q0-3-3-3h-3m3-3-3 3 3 3"),
    ("Total Issues", "M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0M10 6v5m0 3v.2"),
    ("Contributed to (last year)", "M17 14H5a2 2 0 0 0 0 4h12V2H5a2 2 0 0 0-2 2v12M7 3v6l2-1 2 1V3"),
]


def general(values):
    body = []
    for i, ((label, icon), value) in enumerate(zip(ROWS, values)):
        y = 71 + 30 * i
        body.extend([
            f'<path transform="translate(24 {y-16})" d="{icon}" fill="none" '
            f'stroke="{PURPLE}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
            text(55, y, label, weight=700), text(322, y, value, anchor="end")])
    body.extend([
        '<circle cx="442" cy="124" r="62" fill="none" stroke="#2A2A3B" stroke-width="9"/>',
        '<circle cx="442" cy="124" r="62" fill="none" stroke="#A78BFA" stroke-width="9" '
        'stroke-dasharray="342 48" stroke-linecap="round" transform="rotate(-90 442 124)"/>',
        text(442, 129, values[1], 36 if len(values[1]) <= 5 else 25, weight=700, anchor="middle"),
        text(442, 152, "COMMITS", 13, MUTED, 700, "middle")])
    return card("Korotomx's GitHub Stats", body)


def legend(data, metric):
    body = ['<clipPath id="bar"><rect x="24" y="57" width="512" height="16" rx="8"/></clipPath>',
            '<g clip-path="url(#bar)">']
    x = 24
    for _, color, share in data:
        width = share * 512
        body.append(f'<rect x="{x:.3f}" y="57" width="{width+.5:.3f}" height="16" fill="{color}"/>')
        x += width
    body.append('</g>')
    for i, (name, color, share) in enumerate(data):
        x, y = 31 + 270 * (i % 2), 111 + 39 * (i // 2)
        body.extend([f'<circle cx="{x}" cy="{y-6}" r="7" fill="{color}"/>',
                     text(x+18, y, name, min(17, 260 // len(name))),
                     text(x+235, y, f"{share:.1%}", 17, MUTED, anchor="end")])
    return card("Top Languages by " + metric, body)


def chart(counts):
    peak = max(counts)
    step = max(1, math.ceil(peak / 4))
    body = []
    for i in range(5):
        y = 176 - 29 * i
        body.extend([f'<path d="M49 {y}H537" stroke="#2A2A3B"/>',
                     text(40, y+5, step*i, 15, MUTED, anchor="end")])
    for hour, count in enumerate(counts):
        x = 63 + 20 * hour
        height = 29 * count / step
        color = ORANGE if count == peak else PURPLE
        body.append(f'<rect x="{x-7}" y="{176-height:.2f}" width="14" height="{height:.2f}" '
                    f'rx="3" fill="{color}"><title>{hour}:00 · {count}</title></rect>')
        if hour in (0, 6, 12, 18, 23):
            body.append(text(x, 200, hour, 15, MUTED, anchor="middle"))
    return card("Commits (Asia/Shanghai)", body)


def main():
    output = ROOT / "assets"
    output.mkdir(exist_ok=True)
    jobs = [
        ("3-stats", "general", stats, general, ["3", "1.2k", "0", "0", "6"]),
        ("2-most-commit-language", "languages-commit", languages,
         lambda data: legend(data, "Commit"), [
             ("HTML", "#e34c26", .796), ("TypeScript", "#3178c6", .067),
             ("Python", "#3572A5", .062), ("C", "#555555", .056),
             ("JavaScript", "#f1e05a", .019)]),
        ("1-repos-per-language", "languages-repo", languages,
         lambda data: legend(data, "Repo"), [
             ("TypeScript", "#3178c6", .375), ("Python", "#3572A5", .25),
             ("C++", "#f34b7d", .125), ("HTML", "#e34c26", .125),
             ("JavaScript", "#f1e05a", .125)]),
        ("4-productive-time", "commits-hour", hours, chart,
         [10, 4, 0, 7, 2, 0, 0, 1, 1, 1, 17, 7, 9, 11, 22, 9, 22, 14, 12, 22, 15, 21, 18, 8]),
    ]
    for source, name, parse, render, fallback in jobs:
        target = output / f"stats-{name}.svg"
        try:
            data = parse(ET.parse(SOURCE / f"{source}.svg").getroot())
            svg = render(data)
            print(source, data)
        except (OSError, ET.ParseError, LookupError, ValueError, AttributeError, ArithmeticError) as error:
            print(f"Warning: {source}: {error}. Using previous card or bundled snapshot.")
            if target.is_file():
                continue
            svg = render(fallback)
        target.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
