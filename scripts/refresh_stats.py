"""Refresh the two terminal portraits and their accessible text together."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
URL = "https://mashateayoub.com/api/github-activity?history=all"


def summarize(data):
    if (data["username"] != "mashateayoub" or data["historyComplete"] is not True
            or data["stale"] is not False):
        raise ValueError("Expected fresh, complete mashateayoub history")
    days = data["days"]
    start = date.fromisoformat(days[0]["date"])
    end = date.fromisoformat(days[-1]["date"])
    today = datetime.now(timezone.utc).date()
    if start != date(2020, 7, 8) or abs((today - end).days) > 1:
        raise ValueError("Unexpected history range")
    for i, day in enumerate(days):
        if day["date"] != (start + timedelta(days=i)).isoformat():
            raise ValueError("Non-contiguous history")
    counts = [day["count"] for day in days]
    repos = data["publicRepos"]
    if any(type(n) is not int or n < 0 for n in [repos, *counts]):
        raise ValueError("Invalid GitHub count")
    return dict(date=end.isoformat(), repos=f"{repos:,}",
                year=f"{sum(counts[-365:]):,}", total=f"{sum(counts):,}")


def glyphs(value, suffix):
    # JetBrains Mono outlines are embedded in each SVG. Advance is 10.2 at 17px.
    parts = [f'<use href="#stat{"0123456789,-".index(c)}" x="{i*10.2:.1f}"/>'
             for i, c in enumerate(value)]
    if suffix:
        parts.append(f'<use href="#{suffix}" x="{(len(value)+1)*10.2:.1f}"/>')
    return "".join(parts)


def render(source, stats, is_svg):
    replacements = [
        (r"Repos [\d,]+ public", f"Repos {stats['repos']} public"),
        (r"Last year [\d,]+ contributions", f"Last year {stats['year']} contributions"),
        (r"All time [\d,]+ contributions", f"All time {stats['total']} contributions"),
        (r"GitHub snapshot [\d-]+", f"GitHub snapshot {stats['date']}"),
    ]
    for pattern, value in replacements:
        source, count = re.subn(pattern, value, source)
        if count != (2 if is_svg else 1):
            raise ValueError(f"Unexpected stat labels for {pattern}")
    if is_svg:
        for key, suffix in (("date", ""), ("repos", "public"),
                            ("year", "contributions"), ("total", "contributions")):
            begin, finish = f"<!--{key}-->", f"<!--/{key}-->"
            content = begin + glyphs(stats[key], suffix) + finish
            source, count = re.subn(begin + ".*?" + finish, content, source)
            if count != 1:
                raise ValueError(f"Missing or duplicate {key} marker")
        ElementTree.fromstring(source)
    return source


def main():
    with urlopen(URL, timeout=30) as response:
        stats = summarize(json.load(response))
    paths = [ROOT / "README.md", ROOT / "assets/profile-terminal.svg",
             ROOT / "assets/profile-terminal-phone.svg"]
    updates = {p: render(p.read_text(), stats, p.suffix == ".svg") for p in paths}
    for path, content in updates.items():
        path.write_text(content)
    print(stats)


if __name__ == "__main__":
    main()
