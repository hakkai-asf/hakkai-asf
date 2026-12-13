"""Refresh transparent contribution and language graphics for the profile."""

from collections import Counter
from datetime import date, timedelta
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import os
import re

USER = "hakkai-asf"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def api(url, params=None):
    if params:
        url += ("&" if "?" in url else "?") + urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "hakkai-profile-metrics"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def txt(x, y, value, size=14, color="#969696", weight="normal", anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" '
            f'font-family="Arial,Helvetica,sans-serif" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def start(width, height, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{escape(title)}">']


def save(name, parts):
    (ASSETS / name).write_text("\n".join([*parts, "</svg>"]), encoding="utf-8")


repos = [r for r in api(f"https://api.github.com/users/{USER}/repos",
                        {"per_page": 100, "type": "owner"})
         if not r["fork"] and not r["private"]]
if not repos:
    raise RuntimeError("No public repositories returned; keeping existing graphics")

languages = Counter()
for repo in repos:
    languages.update(api(repo["languages_url"]))
total_bytes = sum(languages.values())
if not total_bytes:
    raise RuntimeError("No language data returned; keeping existing graphic")
top = languages.most_common(5)
other = total_bytes - sum(value for _, value in top)
if other:
    top.append(("Other", other))

# One proportional strip and a compact legend, with no card background.
w, h = 760, 137
parts = start(w, h, "Most used languages by code bytes in public repositories")
light_shades = ["#181818", "#484848", "#6c6c6c", "#8e8e8e", "#acacac", "#c8c8c8"]
light_rules = [
    f"rect:nth-of-type({index}), circle:nth-of-type({index}) {{ fill: {shade}; }}"
    for index, shade in enumerate(light_shades, start=1)
]
parts.append('<style>@media (prefers-color-scheme: light) { text { fill: #424242; } '
             + " ".join(light_rules) + " }</style>")
parts.append(txt(0, 18, "LANGUAGES", 13, "#a0a0a0", "bold"))
parts.append(txt(w, 18, "PUBLIC REPOSITORIES / CODE BYTES", 10, "#858585", anchor="end"))
shades = ["#ffffff", "#c9c9c9", "#999999", "#707070", "#505050", "#303030"]
cursor = 0.0
for i, (_, value) in enumerate(top):
    span = w * value / total_bytes
    parts.append(f'<rect x="{cursor:.2f}" y="32" width="{span:.2f}" height="7" fill="{shades[i]}"/>')
    cursor += span
for i, (name, value) in enumerate(top):
    col, row = i % 3, i // 3
    x, y = col * 260, 70 + row * 38
    parts.append(f'<circle cx="{x+4}" cy="{y-4}" r="4" fill="{shades[i]}"/>')
    parts.append(txt(x+16, y, name.upper(), 12, "#b4b4b4", "bold"))
    parts.append(txt(x+228, y, f"{value * 100 / total_bytes:.1f}%", 12, "#b4b4b4", anchor="end"))
save("languages.svg", parts)

url = f"https://github.com/users/{USER}/contributions"
with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
    html = response.read().decode("utf-8")
pattern = re.compile(r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"[^>]*></td>\s*<tool-tip[^>]*>(.*?)</tool-tip>', re.S)
days = []
for day, level, tip in pattern.findall(html):
    label = unescape(re.sub(r"<[^>]+>", "", tip))
    match = re.search(r"(\d+) contributions?", label)
    days.append((date.fromisoformat(day), int(level), int(match.group(1)) if match else 0))
if len(days) < 350:
    raise RuntimeError("Contribution calendar was incomplete; keeping existing graphic")

days.sort()
first_sunday = days[0][0] - timedelta(days=(days[0][0].weekday() + 1) % 7)
total_contributions = sum(count for _, _, count in days)


def contribution_grid(name, palette, foreground, muted):
    parts = start(760, 163, "GitHub contribution calendar for the last year")
    parts.append(txt(0, 17, "GITHUB CONTRIBUTIONS", 13, foreground, "bold"))
    parts.append(txt(760, 17, f"{total_contributions:,} IN THE LAST YEAR", 11, muted, anchor="end"))
    seen_months = set()
    for day, level, _ in days:
        week = (day - first_sunday).days // 7
        weekday = (day.weekday() + 1) % 7
        x, y = 48 + week * 13.1, 50 + weekday * 14
        parts.append(f'<rect x="{x:.1f}" y="{y}" width="10" height="10" rx="1.5" fill="{palette[level]}"/>')
        key = (day.year, day.month)
        if day.day <= 7 and key not in seen_months:
            parts.append(txt(f"{x:.1f}", 42, day.strftime("%b").upper(), 10, muted))
            seen_months.add(key)
    for weekday, label in ((1, "MON"), (3, "WED"), (5, "FRI")):
        parts.append(txt(0, 59 + weekday * 14, label, 9, muted))
    save(name, parts)


contribution_grid("contribution-grid-dark.svg",
                  ["#272727", "#4c4c4c", "#797979", "#b5b5b5", "#f5f5f5"],
                  "#e8e8e8", "#9b9b9b")
contribution_grid("contribution-grid-light.svg",
                  ["#e5e5e5", "#c6c6c6", "#999999", "#666666", "#202020"],
                  "#222222", "#666666")

print(f"Updated {len(repos)}-repo language index and {total_contributions} contributions")
