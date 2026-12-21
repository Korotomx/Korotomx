#!/usr/bin/env python3
"""Give both profile stat cards the same intrinsic height."""
import re
from pathlib import Path

FILES = [Path("profile/stats.svg"), Path("profile/top-langs.svg")]


def root_size(svg: str):
    m = re.search(r'<svg\b[^>]*?\bwidth="([\d.]+)"[^>]*?\bheight="([\d.]+)"[^>]*?viewBox="0 0 ([\d.]+) ([\d.]+)"', svg, re.S)
    return (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))) if m else None


def shift_y(svg: str, testid: str, dy: float) -> str:
    pattern = re.compile(r'(data-testid="' + testid + r'"\s+transform="translate\(([-\d.]+),\s*([-\d.]+)\)")')
    def repl(m):
        x, y = float(m.group(2)), float(m.group(3)) + dy
        return f'data-testid="{testid}"\n        transform="translate({x:g}, {y:g})"'
    return pattern.sub(repl, svg, count=1)


def main() -> None:
    texts, sizes = [], []
    for path in FILES:
        if not path.exists():
            return
        svg = path.read_text(encoding="utf-8")
        size = root_size(svg)
        if not size:
            return
        texts.append(svg)
        sizes.append(size)

    max_h = max(s[1] for s in sizes)
    for path, svg, (w, h, vw, vh) in zip(FILES, texts, sizes):
        if h < max_h:
            dy = round((max_h - h) / 2, 2)
            svg = svg.replace(f'width="{w:g}"\n        height="{h:g}"\n        viewBox="0 0 {vw:g} {vh:g}"',
                              f'width="{w:g}"\n        height="{max_h:g}"\n        viewBox="0 0 {vw:g} {max_h:g}"', 1)
            svg = shift_y(svg, "card-title", dy)
            svg = shift_y(svg, "main-card-body", dy)
            path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
