#!/usr/bin/env python3
"""Render the Selected work cards and rewrite the README section.

Adapted from mizorewww's update_readme.py pattern: fetch live GitHub data,
render fixed-size cards into assets/, then replace the marked README section.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README_PATH = ROOT / "README.md"
ASSETS_DIR = ROOT / "assets"
OWNER = "Korotomx"

WORK = [
    {
        "repo": "Korotomx/TRIAL",
        "title": "Korotomx/TRIAL",
        "description": "Backward — turns a paper, lecture note or transcript into a prerequisite graph, with every edge backed by a quote.",
        "language": "TypeScript",
        "extra": '<p align="left"><sub><a href="https://prereq-graph-za77za4aexl.qoder.zone/">Live demo ↗</a></sub></p>',
    },
    {
        "repo": "Korotomx/foundhidden",
        "title": "Korotomx/foundhidden",
        "description": "Reproducible visual lab for the FoundHidden / Obama algorithm: pixel inspector, solution library, preview and comparison, 100 tests.",
        "language": "Python",
    },
    {
        "repo": "Korotomx/cloudcampus-helper",
        "title": "Korotomx/cloudcampus-helper",
        "description": "Local browser automation for Moodle / H5P coursework: extract, answer, fill in the real UI, report.",
        "language": "JavaScript",
    },
    {
        "repo": None,
        "title": "Korotomx/STD",
        "description": "Personal knowledge base for mathematics, AI, systems, robotics and engineering notes.",
        "language": "Markdown",
        "private": True,
    },
]

PALETTE = {
    "bg": "#12121B", "border": "#2A2A3B", "title": "#A78BFA",
    "text": "#E5E7EB", "gray": "#9CA3AF", "icon": "#A78BFA", "accent": "#EE8F4E",
}
LANGUAGE_COLORS = {
    "TypeScript": "#3178C6", "Python": "#3572A5",
    "JavaScript": "#F1E05A", "Markdown": "#83B4EB", "C++": "#F34B7D",
    "C": "#555555", "HTML": "#E34C26", "Rust": "#DEA584",
}
REPO_OCTICON = "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8zM5 12.25v3.25a.25.25 0 00.4.2l1.45-1.087a.25.25 0 01.3 0L8.6 15.7a.25.25 0 00.4-.2v-3.25a.25.25 0 00-.25-.25h-3.5a.25.25 0 00-.25.25z"
STAR_OCTICON = "M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28l4.21-.611L7.327.668A.75.75 0 018 .25zm0 2.445L6.615 5.5a.75.75 0 01-.564.41l-3.097.45 2.24 2.184a.75.75 0 01.216.664l-.528 3.084 2.769-1.456a.75.75 0 01.698 0l2.77 1.456-.53-3.084a.75.75 0 01.216-.664l2.24-2.183-3.096-.45a.75.75 0 01-.564-.41L8 2.694v.001z"
FORK_OCTICON = "M5 3.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm0 2.122a2.25 2.25 0 10-1.5 0v.878A2.25 2.25 0 005.75 8.5h1.5v2.128a2.251 2.251 0 101.5 0V8.5h1.5a2.25 2.25 0 002.25-2.25v-.878a2.25 2.25 0 10-1.5 0v.878a.75.75 0 01-.75.75h-4.5A.75.75 0 015 6.25v-.878zm3.75 7.378a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm3-8.75a.75.75 0 100-1.5.75.75 0 000 1.5z"
COMMIT_OCTICON = "M10.5 7.75a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0zm1.43.75a4.002 4.002 0 01-7.86 0H.75a.75.75 0 110-1.5h3.32a4.001 4.001 0 017.86 0h3.32a.75.75 0 110 1.5h-3.32z"


def http_get(url: str, headers: dict[str, str] | None = None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Korotomx-profile-sync/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()


def github_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def api_json(url: str):
    return json.loads(http_get(url, github_headers()).decode("utf-8"))


def fetch_commit_count(username: str, full_name: str) -> int:
    try:
        data = api_json(f"https://api.github.com/search/commits?q={urllib.parse.quote(f'author:{username} repo:{full_name}')}&per_page=1")
        count = int(data.get("total_count", 0))
        if count > 0:
            return count
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        pass
    try:
        items = api_json(f"https://api.github.com/repos/{full_name}/contributors?per_page=100")
        if isinstance(items, list):
            node = next((c for c in items if c.get("login") == username), None)
            if node and node.get("contributions"):
                return int(node["contributions"])
    except (urllib.error.URLError, TimeoutError, ValueError):
        pass
    return 0


def compact(count: int) -> str:
    if count < 1000:
        return str(count)
    return f"{count / 1000:.1f}k".replace(".0k", "k")


def estimate_width(text: str, font_px: float) -> float:
    total = 0.0
    for ch in text:
        if ord(ch) > 0x2E80:
            total += font_px * 1.02
        elif ch in "ilI.,:;'!| ":
            total += font_px * 0.34
        elif ch in "mwMW@%":
            total += font_px * 0.82
        else:
            total += font_px * 0.56
    return total


def truncate(text: str, max_px: float = 676.0) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip()) or "No description provided."
    if estimate_width(text, 13.0) <= max_px:
        return text
    out, width = [], 0.0
    budget = max_px - estimate_width("...", 13.0)
    for ch in text:
        w = estimate_width(ch, 13.0)
        if width + w > budget:
            break
        out.append(ch)
        width += w
    cut = "".join(out).rstrip()
    if " " in cut and all(ord(c) < 128 for c in cut[-12:]):
        sp = cut.rfind(" ")
        if sp > len(cut) - 14:
            cut = cut[:sp].rstrip(" ,;:-")
    return cut + "..."


def render_card(item: dict, data: dict, slug: str) -> str:
    title = html.escape(item["title"])
    desc = html.escape(truncate(data.get("description") or item["description"]))
    lang = data.get("language") or item["language"]
    lang_color = LANGUAGE_COLORS.get(lang, "#EE8F4E")
    stars = int(data.get("stars") or 0)
    forks = int(data.get("forks") or 0)
    commits = int(data.get("commits") or 0)
    commit_label = f"{commits:,} {'commit' if commits == 1 else 'commits'}"

    meta = []
    cx = 0.0
    meta.append(f'<g transform="translate({cx:.1f}, 0)"><g data-testid="primary-lang"><circle cx="0" cy="-5" r="6" fill="{lang_color}" /><text data-testid="lang-name" class="gray" x="15">{html.escape(lang)}</text></g></g>')
    cx += 15 + estimate_width(lang, 12) + 18
    if stars > 0:
        s = compact(stars)
        meta.append(f'<g transform="translate({cx:.1f}, 0)"><svg class="icon" y="-12" viewBox="0 0 16 16" width="16" height="16"><path fill-rule="evenodd" d="{STAR_OCTICON}"/></svg><text class="gray" x="20" y="0">{s}</text></g>')
        cx += 20 + estimate_width(s, 12) + 18
    if forks > 0:
        s = compact(forks)
        meta.append(f'<g transform="translate({cx:.1f}, 0)"><svg class="icon" y="-12" viewBox="0 0 16 16" width="16" height="16"><path fill-rule="evenodd" d="{FORK_OCTICON}"/></svg><text class="gray" x="20" y="0">{s}</text></g>')
        cx += 20 + estimate_width(s, 12) + 18
    if item.get("private"):
        meta.append(f'<g transform="translate({cx:.1f}, 0)"><text class="gray" x="0" y="0">Private · 900+ notes</text></g>')
    else:
        meta.append(f'<g transform="translate({cx:.1f}, 0)"><svg class="icon" y="-12" viewBox="0 0 16 16" width="16" height="16"><path fill-rule="evenodd" d="{COMMIT_OCTICON}"/></svg><text class="gray" x="20" y="0">{commit_label}</text></g>')

    return f'''<svg width="738" height="120" viewBox="0 0 738 120" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
  <title>{title}</title>
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, -apple-system, BlinkMacSystemFont, Sans-Serif; fill: {PALETTE['title']}; }}
    .description {{ font: 400 13px 'Segoe UI', Ubuntu, -apple-system, BlinkMacSystemFont, Sans-Serif; fill: {PALETTE['text']}; }}
    .gray {{ font: 400 12px 'Segoe UI', Ubuntu, -apple-system, BlinkMacSystemFont, Sans-Serif; fill: {PALETTE['gray']}; }}
    .icon {{ fill: {PALETTE['icon']}; }}
  </style>
  <rect x="0.5" y="0.5" rx="12" width="737" height="119" fill="{PALETTE['bg']}" stroke="{PALETTE['border']}"/>
  <g transform="translate(25, 35)">
    <svg class="icon" x="0" y="-13" viewBox="0 0 16 16" width="16" height="16"><path fill-rule="evenodd" d="{REPO_OCTICON}"/></svg>
    <text x="25" y="0" class="header">{title}</text>
  </g>
  <g transform="translate(0, 55)">
    <text class="description" x="25" y="-5"><tspan dy="1.2em" x="25">{desc}</tspan></text>
    <g transform="translate(30, 45)">
      {''.join(meta)}
    </g>
  </g>
</svg>
'''


def replace_section(content: str, body: str) -> str:
    pattern = re.compile(r"(<!-- SELECTED_WORK:START -->).*?(<!-- SELECTED_WORK:END -->)", re.DOTALL)
    replacement = f"<!-- SELECTED_WORK:START -->\n{body}\n<!-- SELECTED_WORK:END -->"
    new_content, count = pattern.subn(lambda _: replacement, content)
    if count == 0:
        raise RuntimeError("Marker SELECTED_WORK not found in README.md")
    return new_content


def main() -> int:
    ASSETS_DIR.mkdir(exist_ok=True)
    readme = README_PATH.read_text(encoding="utf-8")
    rows = []
    for idx, item in enumerate(WORK, start=1):
        data = {"language": item["language"]}
        if item["repo"]:
            try:
                info = api_json(f"https://api.github.com/repos/{item['repo']}")
                data = {
                    "description": info.get("description") or item["description"],
                    "language": info.get("language") or item["language"],
                    "stars": info.get("stargazers_count", 0),
                    "forks": info.get("forks_count", 0),
                    "commits": fetch_commit_count(OWNER, item["repo"]),
                }
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
                print(f"Warning: {item['repo']} fetch failed ({exc}); using fallback", file=sys.stderr)
                data["commits"] = 0
        svg = render_card(item, data, f"work-{idx}")
        path = ASSETS_DIR / f"work-{idx}.svg"
        path.write_text(svg, encoding="utf-8")
        version = hashlib.sha256(svg.encode("utf-8")).hexdigest()[:12]
        alt = f"{item['title']} — {truncate(data.get('description') or item['description'], 120)}"
        href = f"https://github.com/{item['repo']}" if item["repo"] else ""
        img = f'<img align="center" alt="{html.escape(alt)}" src="./assets/work-{idx}.svg?v={version}" />'
        if href:
            body = f'<p align="left">\n  <a href="{href}">{img}</a>\n</p>'
        else:
            body = f'<p align="left">\n  {img}\n</p>'
        if item.get("extra"):
            body += "\n" + item["extra"]
        rows.append(body)
    readme = replace_section(readme, "\n".join(rows))
    README_PATH.write_text(readme, encoding="utf-8")
    print("rendered", len(WORK), "work cards")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
