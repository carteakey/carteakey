#!/usr/bin/env python3
"""Update the latest blog posts section in README.md from carteakey.dev/feed.json."""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

FEED_URL = "https://carteakey.dev/feed.json"
MAX_POSTS = 5
START_MARKER = "<!-- BLOG-POST-LIST:START -->"
END_MARKER = "<!-- BLOG-POST-LIST:END -->"
README_PATH = Path(__file__).resolve().parents[2] / "README.md"


def fetch_posts(url: str = FEED_URL, limit: int = MAX_POSTS) -> list[tuple[str, str]]:
    """Fetch up to `limit` (title, url) pairs from a JSON Feed 1.1 endpoint."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "carteakey-profile-updater/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.load(resp)

    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError(f"Feed at {url} returned no items")

    posts: list[tuple[str, str]] = []
    for item in items:
        title = str(item.get("title") or "").strip()
        post_url = str(item.get("url") or "").strip()
        if title and post_url:
            posts.append((title, post_url))
        if len(posts) >= limit:
            break

    if not posts:
        raise ValueError(f"Feed at {url} contained no valid post entries")
    return posts


def format_post_list(posts: list[tuple[str, str]]) -> str:
    """Format (title, url) pairs as Markdown list items safe for MD009/MD012."""
    lines = []
    for title, post_url in posts:
        safe_title = re.sub(r"\s+", " ", title).replace("]", r"\]")
        lines.append(f"- [{safe_title}]({post_url})")
    return "\n".join(lines)


def update_readme(readme_path: Path = README_PATH) -> bool:
    """Replace the BLOG-POST-LIST block in README.md. Return True if modified."""
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}\n(?:.*?\n)?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(
            f"Could not find {START_MARKER} ... {END_MARKER} markers in {readme_path}"
        )

    posts = fetch_posts()
    rendered = format_post_list(posts)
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
