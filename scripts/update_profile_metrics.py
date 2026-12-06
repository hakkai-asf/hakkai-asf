"""Refresh transparent contribution and language graphics for the profile."""

from collections import Counter
from datetime import date, datetime, timezone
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
pattern = re.compile(r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="\d"[^>]*></td>\s*<tool-tip[^>]*>(.*?)</tool-tip>', re.S)
days = []
for day, tip in pattern.findall(html):
    label = unescape(re.sub(r"<[^>]+>", "", tip))
    match = re.search(r"(\d+) contributions?", label)
    days.append((date.fromisoformat(day), int(match.group(1)) if match else 0))
if len(days) < 350:
    raise RuntimeError("Contribution calendar was incomplete; keeping existing graphic")

# Twelve consecutive calendar months, including the current partial month.
today = datetime.now(timezone.utc).date()
months = []
for offset in range(11, -1, -1):
    year = today.year + (today.month - 1 - offset) // 12
    month = (today.month - 1 - offset) % 12 + 1
    months.append((year, month))
monthly = Counter()
for day, count in days:
    monthly[(day.year, day.month)] += count
values = [monthly[key] for key in months]
maximum = max(1, max(values))
w, h = 760, 214
parts = start(w, h, "GitHub contribution line graph for the last twelve calendar months")
parts.append(txt(0, 18, "CONTRIBUTION GRAPH", 13, "#a0a0a0", "bold"))
parts.append(txt(w, 18, f"{sum(values):,} CONTRIBUTIONS", 11, "#a0a0a0", anchor="end"))
for fraction in (0, .5, 1):
    y = 165 - 120 * fraction
    parts.append(f'<line x1="18" y1="{y:.1f}" x2="750" y2="{y:.1f}" stroke="#777777" stroke-opacity=".22" stroke-width="1"/>')
points = []
for i, ((year, month), value) in enumerate(zip(months, values)):
    x = 18 + i * 732 / 11
    y = 165 - 120 * value / maximum
    points.append((x, y))
    parts.append(txt(f"{x:.1f}", 194, date(year, month, 1).strftime("%b").upper(), 10, "#8e8e8e", anchor="middle"))
coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
parts.append(f'<polyline points="{coords}" fill="none" stroke="#121212" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
parts.append(f'<polyline points="{coords}" fill="none" stroke="#f4f4f4" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>')
for x, y in points:
    parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#f4f4f4" stroke="#121212" stroke-width="1.5"/>')
save("commit-history.svg", parts)

print(f"Updated {len(repos)}-repo language index and {sum(values)} monthly contributions")
