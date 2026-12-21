"""Render Selected work cards, retaining prior counts when GitHub is unavailable."""
import json
import os
import sys
import xml.etree.ElementTree as ET
from html import escape
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parents[1] / "profile"
OWNER = "Korotomx"
CARDS = [
    ("backward", "TRIAL", "Backward", "TypeScript",
     "Turns a paper, lecture note or transcript into a prerequisite graph — every node anchored to a quote, every edge carrying a warrant."),
    ("foundhidden", "foundhidden", "foundhidden", "Python",
     "Reproducible visual lab for the FoundHidden / Obama algorithm: pixel inspector, solution library, preview and comparison, 100 tests."),
    ("cloudcampus", "cloudcampus-helper", "cloudcampus-helper", "JavaScript",
     "Local browser automation for Moodle / H5P coursework: extract, answer, fill in the real UI, report."),
    ("std", None, "STD", "Markdown",
     "Personal knowledge base for mathematics, AI, systems, robotics and engineering notes."),
]
COLORS = {"TypeScript": "#3178C6", "Python": "#3572A5",
          "JavaScript": "#F1E05A", "Markdown": "#83B4EB"}
ICONS = {
    "repo": "M4 13V4Q4 2 6 2H16V14H6A2 2 0 0 0 6 18H16V14M4 13V16M8 6H12",
    "stars": "M10 2L12.5 7.2L18.2 8L14 12L15 17.7L10 15L5 17.7L6 12L1.8 8L7.5 7.2Z",
    "forks": "M7 4a2 2 0 1 1-4 0a2 2 0 1 1 4 0M17 4a2 2 0 1 1-4 0a2 2 0 1 1 4 0M5 6V8Q5 10 10 10Q15 10 15 8V6M10 10V14M12 16a2 2 0 1 1-4 0a2 2 0 1 1 4 0",
    "commits": "M1 10H6M14 10H19M14 10a4 4 0 1 1-8 0a4 4 0 1 1 8 0",
    "private": "M4 9H16V17H4ZM6 9V6a4 4 0 0 1 8 0V9M10 12V14",
}


def fetch(endpoint):
    headers = {"Accept": "application/vnd.github+json"}
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        request = Request(f"https://api.github.com/repos/{OWNER}/{endpoint}", headers=headers)
        with urlopen(request, timeout=8) as response:
            return json.load(response)
    except (OSError, HTTPException, ValueError) as error:
        print(f"{endpoint}: {error}", file=sys.stderr)
        return None


def metadata(repo, language, path):
    if not repo:
        return language, {"private": "Private · 900+ notes"}
    try:
        prior = ET.parse(path).getroot().attrib
    except (OSError, ET.ParseError):
        prior = {}
    info = fetch(repo)
    if not isinstance(info, dict):
        info = {}
    language = info.get("language") or prior.get("data-language") or language
    contributors = fetch(f"{repo}/contributors?per_page=100")
    commits = next((c.get("contributions") for c in contributors
                    if isinstance(c, dict) and c.get("login") == OWNER), None
                   ) if isinstance(contributors, list) else None
    counts = {"stars": info.get("stargazers_count"), "forks": info.get("forks_count"),
              "commits": commits}
    return language, {key: str(value) if isinstance(value, int) else prior.get(f"data-{key}", "—")
                      for key, value in counts.items()}


def render(title, description, language, counts):
    attrs = " ".join(f'data-{key}="{value}"' for key, value in counts.items())
    items = []
    for x, (key, value) in zip((182, 292, 402), counts.items()):
        items.append(f'''    <g transform="translate({x} 87)">
      <title>{key.capitalize()}</title>
      <path d="{ICONS[key]}" transform="scale(.85)" fill="none" stroke="#9CA3AF" stroke-width="1.7"/>
      <text x="23" y="13">{value}</text>
    </g>''')
    language = escape(language)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="126" viewBox="0 0 860 126" data-language="{language}" {attrs}
     font-family="Arial, Liberation Sans, sans-serif" stroke-linecap="round" stroke-linejoin="round">
  <title>{title} — {description}</title>
  <rect width="860" height="126" fill="#0B0B12"/>
  <rect x=".5" y=".5" width="859" height="125" rx="12" fill="#12121B" stroke="#2A2A3B"/>
  <path transform="translate(22 20)" d="{ICONS['repo']}" fill="none" stroke="#EE8F4E" stroke-width="1.8"/>
  <text x="50" y="38" font-size="22" font-weight="bold" fill="#A78BFA">{title}</text>
  <text x="24" y="68" font-size="13" fill="#E5E7EB">{description}</text>
  <g font-size="14" fill="#9CA3AF">
    <circle cx="30" cy="95" r="6" fill="{COLORS.get(language, '#EE8F4E')}"/>
    <text x="44" y="100">{language}</text>
{chr(10).join(items)}
  </g>
</svg>
'''


def main():
    OUTPUT.mkdir(exist_ok=True)
    for slug, repo, title, language, description in CARDS:
        path = OUTPUT / f"work-{slug}.svg"
        language, counts = metadata(repo, language, path)
        path.write_text(render(title, description, language, counts), encoding="utf-8")


if __name__ == "__main__":
    main()
