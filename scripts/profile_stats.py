"""Generate the GitHub profile card using only public repositories."""
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
COLORS = ["#f5dd72", "#6aaeff", "#85efd1", "#fe997b", "#95acac", "#c5abff"]


def count_languages():
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "VanPhongdev")
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    counts = Counter()
    page = 1
    while True:
        url = f"https://api.github.com/users/{owner}/repos?type=owner&sort=full_name&per_page=100&page={page}"
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            repos = json.load(response)
        for repo in repos:
            if not repo["private"]:
                counts[repo["language"] or "Unclassified"] += 1
        if len(repos) < 100:
            break
        page += 1
    if not counts:
        raise ValueError("No public repositories returned. Keeping existing stats.")
    return counts


def render(counts, date):
    total = sum(counts.values())
    items = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    if len(items) > 6:
        items = items[:5] + [("Other", sum(n for _, n in items[5:]))]
    title = f"{total} public repositories"
    summary = ", ".join(f"{name} {n}" for name, n in items)
    alt = escape(f"{date:%B %Y} · {title} by primary language. {summary}.")
    height = 118 if len(items) <= 3 else 148
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}">',
        f'<title>{alt}</title>',
        f'<rect width="760" height="{height}" rx="15" fill="#0d2929"/>',
        '<g font-family="DejaVu Sans,sans-serif" fill="#eafff7" font-size="16">',
        f'<text x="25" y="36" font-weight="bold">{title}</text>',
        f'<text x="731" text-anchor="end" y="36" fill="#a3cebf" font-size="14">Primary language · {date:%b %Y}</text>',
    ]
    start = 25
    usable = 710 - 4 * (len(items) - 1)
    for i, (language, n) in enumerate(items):
        width = usable * n / total
        x, y = 31 + (i % 3) * 238, 89 + (i // 3) * 30
        color = COLORS[i]
        label = language if len(language) <= 19 else language[:18] + "…"
        lines.extend([
            f'<path stroke="{color}" stroke-width="8" d="M{start:.2f} 57h{width:.2f}"/>',
            f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>',
            f'<text x="{x+13}" y="{y+5}">{escape(label)}  {n}</text>',
        ])
        start += width + 4
    return "\n".join(lines + ["</g></svg>", ""]), alt


if __name__ == "__main__":
    now = datetime.now(timezone(timedelta(hours=7)))
    svg, alt = render(count_languages(), now)
    readme = ROOT / "README.md"
    content, changed = re.subn(
        r'(<img src="\./stats\.svg"[^>]*?alt=")[^"]*"',
        lambda m: m[1] + alt + '"', readme.read_text(encoding="utf-8")
    )
    if changed != 1:
        raise ValueError("Expected exactly one stats image in README.md")
    (ROOT / "stats.svg").write_bytes(svg.encode())
    readme.write_bytes(content.rstrip().encode() + b"\n")
    print(alt)
