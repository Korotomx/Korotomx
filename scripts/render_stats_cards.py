"""Render dark profile cards from the private-inclusive summary SVGs."""
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "profile-summary-card-output/tokyonight"
OUTPUT = ROOT / "assets"
ROWS = [
    ("Total Stars", "Total Stars Earned", "M10 1l3 6 6 1-4.5 4.5 1 6L10 16l-5.5 2.5 1-6L1 8l6-1Z"),
    ("Total Commits", "Total Commits (last year)", "M1 10h4m10 0h4M5 10a5 5 0 1 0 10 0a5 5 0 1 0-10 0"),
    ("Total PRs", "Total PRs", "M4 7v6M10 5h3q3 0 3 3v5M13 2l-3 3 3 3M2 5a2 2 0 1 0 4 0a2 2 0 1 0-4 0M2 15a2 2 0 1 0 4 0a2 2 0 1 0-4 0M14 15a2 2 0 1 0 4 0a2 2 0 1 0-4 0"),
    ("Total Issues", "Total Issues", "M2 10a8 8 0 1 0 16 0a8 8 0 1 0-16 0M10 6v5m0 3v.2"),
    ("Contributed to", "Contributed to (last year)", "M3 16V4q0-2 2-2h12v12H5a2 2 0 0 0 0 4h12v-4M7 2v12"),
]


def read_stats(svg):
    rows = {}
    for node in svg.findall(".//{*}text"):
        rows.setdefault(node.get("y"), []).append((node.text or "").strip())
    stats = {label.rstrip(":"): value for label, value in
             (row for row in rows.values() if len(row) == 2)}
    return [stats[key] for key, _, _ in ROWS]


def arc_share(path):
    # D3 draws the outer arc clockwise about (0, 0), then the inner arc.
    outer = path.split("L", 1)[0]
    if outer.count("A") == 2:  # A full circle needs two semicircles.
        return 1.0
    numbers = re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", outer)
    x, y, _, _, _, _, sweep, end_x, end_y = map(float, numbers)
    angle = math.atan2(end_y, end_x) - math.atan2(y, x)
    return (angle if sweep else -angle) % math.tau / math.tau


def read_languages(svg):
    names = [(node.text or "").strip() for node in svg.findall(".//{*}text")][1:]
    colors = [node.get("fill", "") for node in svg.findall(".//{*}rect[@class='gpsc-item']")]
    shares = [arc_share(node.get("d", "")) for node in svg.findall(".//{*}g[@class='arc']/{*}path")]
    if not (len(names) == len(colors) == len(shares) and all(names)
            and all(re.fullmatch("#[0-9a-fA-F]{6}", c) for c in colors)
            and math.isclose(sum(shares), 1, abs_tol=0.001)):
        raise ValueError("Incomplete language chart")
    items = sorted(zip(names, colors, shares), key=lambda item: -item[2])
    if len(items) > 6:
        items = items[:5] + [("Other", "#9CA3AF", sum(i[2] for i in items[5:]))]
    return items


def card(title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="560" height="220" viewBox="0 0 560 220" font-family="DejaVu Sans, sans-serif" font-size="17" fill="#E5E7EB">
<title>{title}</title>
<rect x=".5" y=".5" width="559" height="219" rx="12" fill="#12121B" stroke="#2A2A3B"/>
<text x="26" y="37" font-size="22" font-weight="bold" fill="#A78BFA">{title}</text>
{body}
</svg>
'''


def stats_card(values):
    body = []
    for i, ((_, label, icon), value) in enumerate(zip(ROWS, values)):
        if not re.fullmatch(r"[0-9][0-9.,]*[kKmMbB]?|—", value) or len(value) > 7:
            raise ValueError("Unexpected stat value")
        y = 73 + 30 * i
        body.append(f'''<path transform="translate(26 {y-16})" d="{icon}" fill="none" stroke="#EE8F4E" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>
<text x="57" y="{y}" font-weight="bold">{label}</text>
<text x="368" y="{y}" text-anchor="end">{value}</text>''')
    size = min(32, 116 // len(values[1]))
    body.append(f'''<circle cx="464" cy="125" r="65" fill="none" stroke="#A78BFA" stroke-width="7"/>
<text x="464" y="126" text-anchor="middle" font-weight="bold" font-size="{size}">{values[1]}</text>
<text x="464" y="151" text-anchor="middle" fill="#9CA3AF" font-size="14" letter-spacing="1.5">COMMITS</text>''')
    return card("Korotomx's GitHub Stats", "\n".join(body))


def languages_card(items):
    if not items:
        return card("Most Used Languages", '<text x="26" y="120">Language data unavailable</text>')
    bar = ['<clipPath id="bar"><rect x="26" y="60" width="508" height="16" rx="8"/></clipPath>',
           '<g clip-path="url(#bar)">']
    legend = []
    left = 26
    for i, (name, color, share) in enumerate(items):
        width = 508 * share
        bar.append(f'<rect x="{left:.3f}" y="60" width="{width:.3f}" height="16" fill="{color}"/>')
        left += width
        x, y = 33 + 266 * (i % 2), 115 + 39 * (i // 2)
        label = name if len(name) <= 14 else name[:13] + "…"
        legend.append(f'''<circle cx="{x}" cy="{y-6}" r="7" fill="{color}"/>
<text x="{x+18}" y="{y}">{escape(label)}</text>
<text x="{x+235}" y="{y}" text-anchor="end" fill="#9CA3AF">{share:.1%}</text>''')
    return card("Most Used Languages", "\n".join(bar + ["</g>"] + legend))


def render(source, target, parse, draw, fallback):
    output = OUTPUT / target
    try:
        content = draw(parse(ET.parse(SOURCE / source).getroot()))
    except (OSError, ET.ParseError, LookupError, ValueError, OverflowError) as error:
        print(f"Warning: {source}: {error}")
        if output.is_file():
            return
        content = draw(fallback)
    output.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    render("3-stats.svg", "stats-github.svg", read_stats, stats_card, ["—"] * len(ROWS))
    render("2-most-commit-language.svg", "stats-languages.svg", read_languages, languages_card, [])
