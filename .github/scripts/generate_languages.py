#!/usr/bin/env python3
"""Generate a compact language card from GitHub's repository language API."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

USERNAME = "PainQisGod"
OUTPUT = Path("assets/top-languages.svg")
API = "https://api.github.com"
COLORS = {
    "Java": "#b07219",
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Kotlin": "#A97BFF",
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "PHP": "#4F5D95",
    "Ruby": "#701516",
    "Shell": "#89e051",
    "Dart": "#00B4AB",
    "Vue": "#41b883",
}

def github_get(path: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "PainQ-profile-language-card",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub API returned HTTP {error.code}: {detail[:500]}") from error

def collect_languages() -> dict[str, int]:
    totals: dict[str, int] = {}
    page = 1
    while True:
        query = urllib.parse.urlencode({
            "type": "owner",
            "sort": "updated",
            "per_page": 100,
            "page": page,
        })
        repos = github_get(f"/users/{USERNAME}/repos?{query}")
        if not repos:
            break
        for repo in repos:
            if repo.get("fork") or repo.get("archived"):
                continue
            languages = github_get(repo["languages_url"].removeprefix(API))
            for language, amount in languages.items():
                totals[language] = totals.get(language, 0) + int(amount)
        if len(repos) < 100:
            break
        page += 1
    return totals

def render(languages: dict[str, int]) -> str:
    ranked = sorted(languages.items(), key=lambda item: item[1], reverse=True)[:6]
    total = sum(value for _, value in ranked)
    width, height = 480, 190
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="480" height="190" rx="10" fill="#101014" stroke="#303039"/>',
        '<style>text{font-family:Arial,Helvetica,sans-serif}.title{fill:#f3f3f3;font-size:16px;font-weight:700}.muted{fill:#a6a6b0;font-size:11px}.name{fill:#e8e8ec;font-size:12px}.pct{fill:#c9c9d1;font-size:11px;text-anchor:end}</style>',
        '<text x="20" y="29" class="title">Most used languages</text>',
        '<text x="460" y="29" class="muted" text-anchor="end">PUBLIC REPOSITORIES</text>',
    ]
    if not ranked or total <= 0:
        parts.append('<text x="20" y="94" class="muted">No public language data found yet.</text>')
    else:
        x, y, gap, bar_width = 20, 51, 23, 440
        for index, (name, amount) in enumerate(ranked):
            yy = y + index * gap
            percent = amount / total * 100
            color = COLORS.get(name, "#8b8b98")
            parts.extend([
                f'<text x="{x}" y="{yy}" class="name">{escape(name)}</text>',
                f'<text x="{x + bar_width}" y="{yy}" class="pct">{percent:.1f}%</text>',
                f'<rect x="{x}" y="{yy + 6}" width="{bar_width}" height="6" rx="3" fill="#303039"/>',
                f'<rect x="{x}" y="{yy + 6}" width="{bar_width * percent / 100:.2f}" height="6" rx="3" fill="{color}"/>',
            ])
    parts.append('<text x="460" y="178" class="muted" text-anchor="end">github.com/PainQisGod</text>')
    parts.append("</svg>")
    return "\n".join(parts)

def main() -> None:
    languages = collect_languages()
    if not languages:
        raise RuntimeError(
            "GitHub returned no language data for public, non-fork repositories. "
            "Refusing to replace the existing card with an empty result."
        )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(languages), encoding="utf-8")
    print("Language totals (bytes):")
    for name, amount in sorted(languages.items(), key=lambda item: item[1], reverse=True):
        print(f"  {name}: {amount:,}")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"::error::{error}", file=sys.stderr)
        raise
