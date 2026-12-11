#!/usr/bin/env python3
"""Update the 12 GB RTX 4070 local leaders badges in README.md from l3ms.carteakey.dev."""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

DASHBOARD_META_URL = "https://l3ms.carteakey.dev/dashboard-meta.json"
L3MS_SITE_URL = "https://l3ms.carteakey.dev"
START_MARKER = "<!-- L3MS-BENCH:START -->"
END_MARKER = "<!-- L3MS-BENCH:END -->"
README_PATH = Path(__file__).resolve().parents[2] / "README.md"


def clean(value: object) -> str:
    """Collapse internal whitespace into single spaces."""
    return re.sub(r"\s+", " ", str(value or "")).strip()


def fetch_language_leaders(url: str = DASHBOARD_META_URL) -> list[dict[str, str]]:
    """Fetch spotlight entries for `lane == 'language'` from dashboard-meta.json."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "carteakey-profile-updater/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.load(resp)

    spotlight = data.get("spotlight")
    if not isinstance(spotlight, list) or not spotlight:
        raise ValueError(f"Dashboard metadata at {url} returned no spotlight entries")

    leaders: list[dict[str, str]] = []
    for item in spotlight:
        if not isinstance(item, dict) or item.get("lane") != "language":
            continue
        title = clean(item.get("title"))
        headline = clean(item.get("headline"))
        if title and headline:
            leaders.append({"title": title, "headline": headline})

    if not leaders:
        raise ValueError(f"Dashboard metadata at {url} contained no language spotlight rows")
    return leaders


def format_leaders(leaders: list[dict[str, str]]) -> str:
    """Format language spotlight rows as flat-square shields.io badges safe for MD009/MD012."""
    lines = []
    for row in leaders:
        short_metric = row["headline"].split("·")[0].strip()
        query = urlencode(
            {
                "label": row["title"],
                "message": short_metric,
                "color": "76B900",
                "style": "flat-square",
                "logo": "nvidia",
                "logoColor": "white",
            }
        )
        alt_text = f"{row['title']}: {short_metric}".replace("]", r"\]")
        lines.append(
            f"[![{alt_text}](https://img.shields.io/static/v1?{query})]({L3MS_SITE_URL})"
        )
    return "\n".join(lines)


def update_readme(readme_path: Path = README_PATH) -> bool:
    """Replace the L3MS-BENCH block in README.md. Return True if modified."""
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}\n(?:.*?\n)?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(
            f"Could not find {START_MARKER} ... {END_MARKER} markers in {readme_path}"
        )

    leaders = fetch_language_leaders()
    rendered = format_leaders(leaders)
    replacement = f"{START_MARKER}\n{rendered}\n{END_MARKER}"
    updated = pattern.sub(lambda _match: replacement, content, count=1)
    if not updated.endswith("\n"):
        updated += "\n"

    if updated == content:
        return False

    readme_path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    changed = update_readme()
    print("README.md updated" if changed else "README.md already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
