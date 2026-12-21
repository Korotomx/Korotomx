#!/usr/bin/env python3
"""Render the self-hosted animated SVG assets for the Korotomx profile README.

Data sources (fetched at render time, pulled in by .github/workflows/profile-assets.yml):
  - GitHub GraphQL: contribution calendar + totals
  - GitHub REST: private STD notebook tree (markdown counts by subject, aggregate only)

Outputs:
  assets/hero-dark.svg / hero-light.svg
  assets/telemetry-dark.svg / telemetry-light.svg
  assets/now-terminal.svg
"""
from __future__ import annotations

import datetime
import json
import math
import os
import sys
import urllib.request

OWNER = "Korotomx"
STD_REPO = "Korotomx/STD"
EXCLUDED_PREFIXES = (".scratch", "Raw", "Archive", "Scripts", "assets")
DISPLAY_NAMES = {
    "Artificial_Intelligence": "AI",
    "Math": "Math",
    "English": "English",
    "Sight": "Sight",
    "Research": "Research",
    "Skills": "Skills",
    "ROS2": "ROS2",
    "LOC": "LOC",
    "Quant": "Quant",
    "Maps": "Maps",
    "Politics": "Politics",
}

THEMES = {
    "dark": {
        "bg": "#0B0B12", "panel": "#12121B", "chip": "#191927", "border": "#2A2A3B",
        "text": "#E5E7EB", "muted": "#9CA3AF", "faint": "#5B6270",
        "accent": "#A78BFA", "accent2": "#EE8F4E", "accent3": "#51CF66",
        "track": "#232334", "bar2": "#7C3AED", "bar2b": "#EE8F4E",
    },
    "light": {
        "bg": "#FAF8F2", "panel": "#FFFFFF", "chip": "#F2EFE6", "border": "#DDD6C8",
        "text": "#1F2430", "muted": "#667085", "faint": "#98A2B3",
        "accent": "#7C3AED", "accent2": "#D97706", "accent3": "#16A34A",
        "track": "#EAE6DC", "bar2": "#7C3AED", "bar2b": "#D97706",
    },
}

SANS = "'Segoe UI','Noto Sans SC','Microsoft YaHei','PingFang SC',sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Noto Sans Mono CJK SC',monospace"


def esc(value) -> str:
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def api_request(url: str, token: str, payload: dict | None = None):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Korotomx-profile-assets",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fetch_contributions(token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
          restrictedContributionsCount
          totalCommitContributions
        }
      }
    }
    """
    data = api_request("https://api.github.com/graphql", token, {"query": query, "variables": {"login": OWNER}})
    collection = data["data"]["user"]["contributionsCollection"]
    days = [d for w in collection["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    total = collection["contributionCalendar"]["totalContributions"]

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    longest = current = 0
    for d in days:
        if d["contributionCount"] > 0:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            streak += 1
        elif d["date"] != days[-1]["date"]:
            break
    return {
        "total": total,
        "days": days,
        "last30": days[-30:],
        "active_days": active_days,
        "streak": streak,
        "longest": longest,
    }


def fetch_std_counts(token: str) -> tuple[int, list[tuple[str, int]], int]:
    tree = api_request(f"https://api.github.com/repos/{STD_REPO}/git/trees/main?recursive=1", token)["tree"]
    counts: dict[str, int] = {}
    for item in tree:
        path = item.get("path", "")
        if item.get("type") != "blob" or not path.endswith(".md"):
            continue
        top = path.split("/", 1)[0] if "/" in path else "(root)"
        if any(path == p or path.startswith(p + "/") for p in EXCLUDED_PREFIXES):
            continue
        counts[top] = counts.get(top, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    return sum(counts.values()), ranked[:8], len(ranked)


def hero_svg(theme: str) -> str:
    c = THEMES[theme]
    w, h = 1280, 300
    cells = []
    for row in range(12):
        for col in range(12):
            dx = (col - 5.5) / 5.5
            dy = (row - 5.5) / 5.5
            dist = math.sqrt(dx * dx + (dy * 1.25) ** 2)
            v = 0.12 + 0.82 * math.exp(-(dist * 1.55) ** 2) + 0.08 * math.cos((col * 0.7 + row * 0.45) * 1.8)
            v = max(0.08, min(1.0, v))
            fill = c["accent2"] if (row, col) in {(2, 8), (8, 3), (9, 9)} else c["accent"]
            delay = (row + col) * 0.07
            x = 76 + col * 18
            y = 42 + row * 18
            cells.append(
                f'<rect class="hero-cell" x="{x}" y="{y}" width="14" height="14" rx="2.5" '
                f'fill="{fill}" fill-opacity="{v:.2f}" style="animation-delay:{delay:.2f}s"/>'
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="hero-title">
<title id="hero-title">Korotomx — What you see is the world</title>
<defs>
  <linearGradient id="hero-bg-{theme}" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{c['bg']}"/>
    <stop offset="0.55" stop-color="{c['panel']}"/>
    <stop offset="1" stop-color="{c['bg']}"/>
  </linearGradient>
  <radialGradient id="hero-glow-{theme}" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{c['accent']}" stop-opacity="0.22"/>
    <stop offset="1" stop-color="{c['accent']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="hero-scan-{theme}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{c['accent']}" stop-opacity="0"/>
    <stop offset="0.5" stop-color="{c['accent']}" stop-opacity="0.55"/>
    <stop offset="1" stop-color="{c['accent']}" stop-opacity="0"/>
  </linearGradient>
</defs>
<style><![CDATA[
  @keyframes heroScan {{ 0% {{ transform: translateY(-18px); opacity: 0; }} 8% {{ opacity: 1; }} 92% {{ opacity: 1; }} 100% {{ transform: translateY(222px); opacity: 0; }} }}
  @keyframes heroCell {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.38; }} }}
  @keyframes heroBlink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
  @keyframes heroDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
  .hero-scan {{ animation: heroScan 5.5s linear infinite; }}
  .hero-cell {{ animation: heroCell 3.6s ease-in-out infinite; }}
  .hero-cursor {{ animation: heroBlink 1.1s steps(1) infinite; }}
  .hero-dot {{ animation: heroDot 1.8s ease-in-out infinite; }}
  @media (prefers-reduced-motion: reduce) {{ .hero-scan, .hero-cell, .hero-cursor, .hero-dot {{ animation: none !important; }} }}
]]></style>
<rect width="{w}" height="{h}" rx="18" fill="url(#hero-bg-{theme})"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="none" stroke="{c['border']}" stroke-width="1"/>
<circle cx="182" cy="150" r="150" fill="url(#hero-glow-{theme})"/>
<circle cx="182" cy="150" r="128" fill="none" stroke="{c['border']}" stroke-width="1" stroke-dasharray="3 7"/>
<circle cx="182" cy="150" r="104" fill="none" stroke="{c['border']}" stroke-width="1"/>
<g>{''.join(cells)}</g>
<rect class="hero-scan" x="68" y="36" width="232" height="34" fill="url(#hero-scan-{theme})"/>
<path d="M68 44 V34 H78 M296 44 V34 H286 M68 258 V268 H78 M296 258 V268 H286" fill="none" stroke="{c['accent']}" stroke-width="2" stroke-linecap="round" opacity="0.75"/>
<text x="68" y="286" font-family="{MONO}" font-size="10.5" fill="{c['muted']}" letter-spacing="1.5">VISION FIELD // 144 RECEPTORS</text>

<text x="360" y="76" font-family="{MONO}" font-size="13" fill="{c['accent']}" letter-spacing="3">KOROTOMX</text>
<text x="357" y="146" font-family="{SANS}" font-size="56" font-weight="700" fill="{c['text']}" letter-spacing="0.5">WHAT YOU SEE</text>
<text x="357" y="206" font-family="{SANS}" font-size="56" font-weight="700" fill="{c['text']}" letter-spacing="0.5">IS THE WORLD.</text>
<rect x="360" y="224" width="8" height="24" rx="2" fill="{c['accent2']}"/>
<text x="380" y="242" font-family="{SANS}" font-size="15.5" fill="{c['muted']}">Learning AI from first principles — mathematics, models, machines, and the notes between.</text>
<text x="358" y="270" font-family="{MONO}" font-size="11.5" fill="{c['muted']}" letter-spacing="2.1">DEEP LEARNING · COMPUTER VISION · GPU DEPLOYMENT · ROBOTICS</text>
<circle class="hero-dot" cx="364" cy="283" r="3.5" fill="{c['accent3']}"/>
<text x="376" y="287" font-family="{MONO}" font-size="11" fill="{c['muted']}" letter-spacing="1">LEARNING IN PUBLIC · BUILDING FROM FIRST PRINCIPLES</text>
</svg>'''


def telemetry_svg(theme: str, contrib: dict, notes_total: int, subject_rows: list[tuple[str, int]], subject_count: int) -> str:
    c = THEMES[theme]
    w, h = 1280, 440
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")

    last30 = contrib["last30"]
    max_day = max((d["contributionCount"] for d in last30), default=1) or 1
    bars = []
    bar_x0, bar_y0, bar_w, bar_gap, bar_max_h = 62, 350, 15, 7, 128
    for i, d in enumerate(last30):
        value = d["contributionCount"]
        bh = max(2.0, (value / max_day) * bar_max_h) if value else 2.0
        x = bar_x0 + i * (bar_w + bar_gap)
        y = bar_y0 - bh
        fill = c["accent2"] if i == len(last30) - 1 and value else (c["accent"] if value else c["track"])
        bars.append(
            f'<rect class="tel-barY" x="{x}" y="{y:.1f}" width="{bar_w}" height="{bh:.1f}" rx="3" '
            f'fill="{fill}" style="animation-delay:{0.03 * i:.2f}s"/>'
        )
    start_label = last30[0]["date"][5:].replace("-", "/")
    end_label = "today " + last30[-1]["date"][5:].replace("-", "/")

    rows = []
    max_notes = max((n for _, n in subject_rows), default=1) or 1
    row_y0, row_step = 168, 27
    for i, (name, n) in enumerate(subject_rows):
        y = row_y0 + i * row_step
        label = DISPLAY_NAMES.get(name, name)
        bw = max(6.0, n / max_notes * 236)
        rows.append(
            f'<text x="798" y="{y + 4}" font-family="{MONO}" font-size="12" fill="{c["muted"]}">{esc(label)}</text>'
            f'<rect x="908" y="{y - 8}" width="236" height="12" rx="4" fill="{c["track"]}"/>'
            f'<rect class="tel-barX" x="908" y="{y - 8}" width="{bw:.1f}" height="12" rx="4" '
            f'fill="url(#tel-grad-{theme})" style="animation-delay:{0.08 * i:.2f}s"/>'
            f'<text x="1224" y="{y + 4}" text-anchor="end" font-family="{MONO}" font-size="12" '
            f'font-weight="600" fill="{c["text"]}">{n}</text>'
        )
    other_notes = notes_total - sum(n for _, n in subject_rows)

    def stat_box(x, label, value):
        return (
            f'<rect x="{x}" y="98" width="104" height="54" rx="10" fill="{c["chip"]}" stroke="{c["border"]}" stroke-width="1"/>'
            f'<text x="{x + 12}" y="118" font-family="{MONO}" font-size="9.5" fill="{c["muted"]}" letter-spacing="1">{esc(label)}</text>'
            f'<text x="{x + 12}" y="141" font-family="{MONO}" font-size="19" font-weight="700" fill="{c["text"]}">{esc(value)}</text>'
        )

    stats = (
        stat_box(414, "CONTRIBUTIONS", f'{contrib["total"]:,}')
        + stat_box(526, "STREAK", f'{contrib["streak"]}d')
        + stat_box(638, "ACTIVE DAYS", f'{contrib["active_days"]}')
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="tel-title">
<title id="tel-title">Korotomx live telemetry — contributions and notebook activity</title>
<defs>
  <linearGradient id="tel-grad-{theme}" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{c['bar2b']}"/>
    <stop offset="1" stop-color="{c['bar2']}"/>
  </linearGradient>
</defs>
<style><![CDATA[
  @keyframes telGrowY {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
  @keyframes telGrowX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
  @keyframes telPulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
  .tel-barY {{ transform-box: fill-box; transform-origin: bottom; animation: telGrowY 0.85s cubic-bezier(0.22, 1, 0.36, 1) both; }}
  .tel-barX {{ transform-box: fill-box; transform-origin: left; animation: telGrowX 0.9s cubic-bezier(0.22, 1, 0.36, 1) both; }}
  .tel-pulse {{ animation: telPulse 1.8s ease-in-out infinite; }}
  @media (prefers-reduced-motion: reduce) {{ .tel-barY, .tel-barX, .tel-pulse {{ animation: none !important; }} }}
]]></style>
<rect width="{w}" height="{h}" rx="18" fill="{c['bg']}"/>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="none" stroke="{c['border']}" stroke-width="1"/>
<circle class="tel-pulse" cx="48" cy="47" r="4.5" fill="{c['accent3']}"/>
<text x="62" y="52" font-family="{MONO}" font-size="14" font-weight="700" fill="{c['text']}" letter-spacing="2">KOROTOMX // LIVE TELEMETRY</text>
<text x="1240" y="52" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{c['muted']}">last sync {today} · auto-refreshed by GitHub Actions</text>
<line x1="36" y1="68" x2="1244" y2="68" stroke="{c['border']}" stroke-width="1"/>

<rect x="36" y="84" width="716" height="316" rx="14" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1"/>
<text x="60" y="116" font-family="{MONO}" font-size="12.5" font-weight="700" fill="{c['accent']}" letter-spacing="2">CONTRIBUTION PULSE</text>
<text x="60" y="136" font-family="{SANS}" font-size="11.5" fill="{c['muted']}">last 30 days · public + private contributions</text>
{stats}
<line x1="60" y1="350" x2="720" y2="350" stroke="{c['border']}" stroke-width="1"/>
<line x1="60" y1="222" x2="720" y2="222" stroke="{c['border']}" stroke-width="0.7" stroke-dasharray="3 6" opacity="0.6"/>
<line x1="60" y1="286" x2="720" y2="286" stroke="{c['border']}" stroke-width="0.7" stroke-dasharray="3 6" opacity="0.6"/>
<text x="60" y="212" font-family="{MONO}" font-size="9.5" fill="{c['faint']}">peak {max_day}</text>
{''.join(bars)}
<text x="62" y="372" font-family="{MONO}" font-size="10.5" fill="{c['muted']}">{start_label}</text>
<text x="716" y="372" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{c['muted']}">{end_label}</text>
<text x="60" y="388" font-family="{SANS}" font-size="10.5" fill="{c['faint']}">longest streak {contrib["longest"]} days · total {contrib["total"]:,} contributions in the last year</text>

<rect x="772" y="84" width="472" height="316" rx="14" fill="{c['panel']}" stroke="{c['border']}" stroke-width="1"/>
<text x="796" y="116" font-family="{MONO}" font-size="12.5" font-weight="700" fill="{c['accent']}" letter-spacing="2">STD NOTEBOOK</text>
<text x="1224" y="116" text-anchor="end" font-family="{MONO}" font-size="11" font-weight="700" fill="{c['text']}">{notes_total} notes</text>
<text x="796" y="136" font-family="{SANS}" font-size="11.5" fill="{c['muted']}">private knowledge base · markdown notes by subject</text>
{''.join(rows)}
<text x="798" y="386" font-family="{SANS}" font-size="10.5" fill="{c['faint']}">+ {other_notes} notes in other subjects · aggregate counts only, content stays private</text>
</svg>'''


def now_terminal_svg(contrib: dict, notes_total: int) -> str:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    template = open(os.path.join(script_dir, "templates", "now-terminal.svg"), encoding="utf-8").read()
    return (
        template
        .replace("{{notes}}", f"{notes_total}")
        .replace("{{streak}}", f"{contrib['streak']}")
        .replace("{{total}}", f"{contrib['total']:,}")
    )


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("missing GH_TOKEN / GITHUB_TOKEN")

    assets = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(assets, exist_ok=True)

    for theme in ("dark", "light"):
        open(os.path.join(assets, f"hero-{theme}.svg"), "w", encoding="utf-8").write(hero_svg(theme))

    contrib = fetch_contributions(token)
    notes_total, rows, subject_count = fetch_std_counts(token)
    for theme in ("dark", "light"):
        svg = telemetry_svg(theme, contrib, notes_total, rows, subject_count)
        open(os.path.join(assets, f"telemetry-{theme}.svg"), "w", encoding="utf-8").write(svg)
    open(os.path.join(assets, "now-terminal.svg"), "w", encoding="utf-8").write(now_terminal_svg(contrib, notes_total))

    print(f"contributions={contrib['total']} streak={contrib['streak']} active_days={contrib['active_days']}")
    print(f"std_notes={notes_total} subjects={subject_count} top={rows}")
    print("wrote hero+telemetry+terminal SVGs to", assets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
