"""Generate dark/light GitHub stats and top languages SVGs for the profile README."""

from __future__ import annotations

import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "ZyrilR")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#161b22",
        "border": "#30363d",
        "title": "#58a6ff",
        "icon": "#58a6ff",
        "text": "#c9d1d9",
        "muted": "#8b949e",
        "track": "#21262d",
    },
    "light": {
        "bg": "#f6f8fa",
        "border": "#d0d7de",
        "title": "#0969da",
        "icon": "#0969da",
        "text": "#24292f",
        "muted": "#57606a",
        "track": "#eaeef2",
    },
}

ICONS = {
    "star": (
        "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 "
        ".416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 "
        "12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 "
        "0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"
    ),
    "commit": (
        "M10.5 7.75a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Zm1.43.75a4.002 "
        "4.002 0 0 1-7.86 0H.75a.75.75 0 1 1 0-1.5h3.32a4.002 4.002 0 0 1 "
        "7.86 0h3.32a.75.75 0 1 1 0 1.5h-3.32Z"
    ),
    "pr": (
        "M7.177 3.073L9.573.677A.25.25 0 0 1 10 .854v4.792a.25.25 0 0 "
        "1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 "
        "1.5.75.75 0 0 0 0-1.5Zm-2.25.75a2.25 2.25 0 1 1 3 2.122v5.256a2.251 "
        "2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25ZM11 2.5h-1V4h1a1 1 "
        "0 0 1 1 1v5.628a2.251 2.251 0 1 0 1.5 0V5A2.5 2.5 0 0 0 11 2.5Zm1 "
        "10.25a.75.75 0 1 1 1.5 0 .75.75 0 0 1-1.5 0ZM3.75 12a.75.75 0 1 0 0 "
        "1.5.75.75 0 0 0 0-1.5Z"
    ),
    "issue": (
        "M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM0 8a8 8 0 1 1 16 "
        "0A8 8 0 0 1 0 8Zm9 3a1 1 0 1 1-2 0 1 1 0 0 1 2 0Zm-.25-6.25a.75.75 "
        "0 0 0-1.5 0v3.5a.75.75 0 0 0 1.5 0v-3.5Z"
    ),
    "repo": (
        "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 "
        "1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 "
        "1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 "
        "0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 "
        ".25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 "
        "0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"
    ),
    "contrib": (
        "M1 2.5A2.5 2.5 0 0 1 3.5 0h8.75a.75.75 0 0 1 .75.75v3.5a.75.75 0 0 "
        "1-1.5 0V1.5h-8a1 1 0 0 0-1 1v6.708A2.493 2.493 0 0 1 3.5 9h3.25a.75.75 "
        "0 0 1 0 1.5H3.5a1 1 0 0 0 0 2h5.75a.75.75 0 0 1 0 1.5H3.5A2.5 2.5 0 "
        "0 1 1 11.5Zm13.23 7.79h-.001l-1.224-1.224v6.184a.75.75 0 0 1-1.5 "
        "0V9.066L10.28 10.29a.75.75 0 0 1-1.06-1.061l2.505-2.504a.75.75 0 0 "
        "1 1.06 0L15.29 9.23a.751.751 0 0 1-.018 1.042.751.751 0 0 1-1.042.018Z"
    ),
}

FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


def fetch_github_data() -> dict:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN or GH_TOKEN environment variable is required.")

    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-stats",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL error {exc.code}: {body}") from exc

    if data.get("errors"):
        raise RuntimeError(f"GitHub GraphQL returned errors: {data['errors']}")

    return data["data"]["user"]


def compute_stats(user: dict) -> tuple[dict, list[tuple[str, float, str]]]:
    repos = user["repositories"]["nodes"]
    contrib = user["contributionsCollection"]

    total_stars = sum(r["stargazerCount"] for r in repos)
    stats = {
        "stars": total_stars,
        "commits": contrib["totalCommitContributions"],
        "prs": contrib["totalPullRequestContributions"],
        "issues": contrib["totalIssueContributions"],
        "repos": user["repositories"]["totalCount"],
        "contributed": contrib["totalRepositoriesWithContributedCommits"],
        "total_contributions": contrib["contributionCalendar"]["totalContributions"],
        "followers": user["followers"]["totalCount"],
    }

    lang_totals: dict[str, dict] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#8b949e"
            size = edge["size"]
            if name not in lang_totals:
                lang_totals[name] = {"size": 0, "color": color}
            lang_totals[name]["size"] += size

    total_bytes = sum(v["size"] for v in lang_totals.values())
    ranked = sorted(lang_totals.items(), key=lambda kv: kv[1]["size"], reverse=True)
    top_langs = [
        (name, (info["size"] / total_bytes) * 100.0 if total_bytes else 0.0, info["color"])
        for name, info in ranked[:6]
    ]
    return stats, top_langs


def render_stats_svg(stats: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    rows = [
        ("star", "Total Stars", f"{stats['stars']:,}"),
        ("commit", "Commits (past year)", f"{stats['commits']:,}"),
        ("pr", "Pull Requests", f"{stats['prs']:,}"),
        ("issue", "Issues", f"{stats['issues']:,}"),
        ("contrib", "Contributed to", f"{stats['contributed']:,}"),
    ]

    width, height = 430, 195
    start_y = 66
    row_gap = 25

    row_parts = []
    for i, (icon_key, label, value) in enumerate(rows):
        y = start_y + i * row_gap
        row_parts.append(
            f'<g transform="translate(24, {y - 12})">'
            f'<svg width="16" height="16" viewBox="0 0 16 16" fill="{t["icon"]}">'
            f'<path d="{ICONS[icon_key]}"/></svg>'
            f'<text x="26" y="13" fill="{t["text"]}" font-family="{FONT_STACK}" '
            f'font-size="13.5" font-weight="500">{html.escape(label)}</text>'
            f'<text x="382" y="13" text-anchor="end" fill="{t["text"]}" font-family="{FONT_STACK}" '
            f'font-size="13.5" font-weight="700">{html.escape(value)}</text>'
            f"</g>"
        )

    title = html.escape(f"{USERNAME}'s GitHub Stats")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img" aria-label="{title}">\n'
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
        f'fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>\n'
        f'  <text x="24" y="34" fill="{t["title"]}" font-family="{FONT_STACK}" '
        f'font-size="16" font-weight="700">{title}</text>\n'
        f'  {"".join(row_parts)}\n'
        f"</svg>\n"
    )


def render_langs_svg(top_langs: list[tuple[str, float, str]], theme_name: str) -> str:
    t = THEMES[theme_name]
    width, height = 340, 195
    bar_x, bar_y, bar_w, bar_h = 24, 54, width - 48, 10

    pct_sum = sum(pct for _, pct, _ in top_langs) or 1.0
    cursor = float(bar_x)
    segments = []
    for i, (_, pct, color) in enumerate(top_langs):
        seg_w = (pct / pct_sum) * bar_w
        if i == len(top_langs) - 1:
            seg_w = (bar_x + bar_w) - cursor
        if seg_w <= 0:
            continue
        segments.append(
            f'<rect x="{cursor:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" '
            f'fill="{html.escape(color)}"/>'
        )
        cursor += seg_w

    legend_items = []
    col_x = [24, 182]
    start_y = 92
    row_gap = 28
    for i, (name, pct, color) in enumerate(top_langs):
        col = i % 2
        row = i // 2
        x = col_x[col]
        y = start_y + row * row_gap
        label = f"{name} {pct:.1f}%"
        legend_items.append(
            f'<g transform="translate({x}, {y})">'
            f'<circle cx="5" cy="-4" r="4.5" fill="{html.escape(color)}"/>'
            f'<text x="16" y="0" fill="{t["text"]}" font-family="{FONT_STACK}" '
            f'font-size="12.5" font-weight="500">{html.escape(label)}</text>'
            f"</g>"
        )

    title = "Most Used Languages"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img" aria-label="{title}">\n'
        f"  <defs>\n"
        f'    <clipPath id="barClip">\n'
        f'      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>\n'
        f"    </clipPath>\n"
        f"  </defs>\n"
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
        f'fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>\n'
        f'  <text x="24" y="34" fill="{t["title"]}" font-family="{FONT_STACK}" '
        f'font-size="16" font-weight="700">{title}</text>\n'
        f'  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{t["track"]}"/>\n'
        f'  <g clip-path="url(#barClip)">{"".join(segments)}</g>\n'
        f'  {"".join(legend_items)}\n'
        f"</svg>\n"
    )


def main() -> int:
    user = fetch_github_data()
    stats, top_langs = compute_stats(user)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (ASSETS_DIR / f"stats-{theme}.svg").write_text(
            render_stats_svg(stats, theme), encoding="utf-8"
        )
        (ASSETS_DIR / f"langs-{theme}.svg").write_text(
            render_langs_svg(top_langs, theme), encoding="utf-8"
        )

    print("Stats:", stats)
    print("Top languages:", [(n, round(p, 1)) for n, p, _ in top_langs])
    return 0


if __name__ == "__main__":
    sys.exit(main())
