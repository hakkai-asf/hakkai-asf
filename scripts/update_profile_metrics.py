"""Refresh monochrome GitHub language and public commit graphics."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import os
import re

USER = "hakkai-asf"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def api(url, params=None):
    if params:
        url += ("&" if "?" in url else "?") + urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "hakkai-profile-metrics"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def txt(x, y, value, size=20, color="#ffffff", weight="normal", anchor="start"):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'


def svg_start(width, height, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">', '<rect width="100%" height="100%" fill="#050505"/>']


repos = [r for r in api(f"https://api.github.com/users/{USER}/repos", {"per_page": 100, "type": "owner"}) if not r["fork"] and not r["private"]]
if not repos:
    raise RuntimeError("No public repositories returned; refusing to overwrite graphics")

languages = Counter()
for repo in repos:
    data = api(repo["languages_url"])
    languages.update(data)
total_bytes = sum(languages.values())
if total_bytes == 0:
    raise RuntimeError("No language data returned")

top = languages.most_common(5)
other = total_bytes - sum(value for _, value in top)
if other:
    top.append(("Other", other))

w, h = 940, 410
pieces = svg_start(w, h, "Language breakdown by code bytes in public repositories")
pieces += [txt(44, 56, "LANGUAGE INDEX", 28, weight="bold"), txt(896, 55, "PUBLIC REPOS / CODE BYTES", 14, "#a8a8a8", anchor="end")]
for i, (name, value) in enumerate(top):
    y = 103 + i * 49
    pct = value * 100 / total_bytes
    pieces += [txt(44, y, name.upper(), 19, weight="bold"), txt(896, y, f"{pct:.1f}%", 20, weight="bold", anchor="end")]
    pieces.append(f'<rect x="44" y="{y+11}" width="852" height="5" fill="#272727"/>')
    pieces.append(f'<rect x="44" y="{y+11}" width="{852*pct/100:.2f}" height="5" fill="#f4f4f4"/>')
pieces.append(txt(44, 390, f"GitHub Linguist · {len(repos)} public repositories · updated {datetime.now(timezone.utc):%d %b %Y} UTC", 14, "#858585"))
pieces.append("</svg>")
(ASSETS / "languages.svg").write_text("\n".join(pieces), encoding="utf-8")

contribution_url = f"https://github.com/users/{USER}/contributions"
with urlopen(Request(contribution_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
    calendar_html = response.read().decode("utf-8")
pattern = re.compile(r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"[^>]*></td>\s*<tool-tip[^>]*>(.*?)</tool-tip>', re.S)
days = []
for day, level, tip in pattern.findall(calendar_html):
    label = unescape(re.sub(r"<[^>]+>", "", tip))
    match = re.search(r"(\d+) contributions?", label)
    count = int(match.group(1)) if match else 0
    days.append((date.fromisoformat(day), int(level), count))
if len(days) < 350:
    raise RuntimeError("Contribution calendar was incomplete; refusing to overwrite graphic")
days.sort()
total_contributions = sum(count for _, _, count in days)
first_sunday = days[0][0] - timedelta(days=(days[0][0].weekday()+1) % 7)
palette = ["#222222", "#555555", "#888888", "#c4c4c4", "#ffffff"]
w, h = 940, 295
pieces = svg_start(w, h, "Monochrome GitHub contribution calendar for the past year")
pieces += [txt(44, 56, "GITHUB HISTORY", 28, weight="bold"), txt(896, 56, f"{total_contributions} CONTRIBUTIONS / 12 MONTHS", 17, "#c9c9c9", anchor="end")]
seen_months = set()
for day, level, count in days:
    week = (day - first_sunday).days // 7
    weekday = (day.weekday()+1) % 7
    x, y = 74 + week * 15, 126 + weekday * 17
    pieces.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{palette[min(level,4)]}"/>')
    key = (day.year, day.month)
    if day.day <= 7 and key not in seen_months:
        pieces.append(txt(x, 110, day.strftime("%b").upper(), 13, "#9a9a9a"))
        seen_months.add(key)
for weekday, label in [(1, "M"), (3, "W"), (5, "F")]:
    pieces.append(txt(44, 136 + weekday * 17, label, 13, "#858585"))
pieces.append(txt(44, 274, f"GitHub contributions include commits and other activity · updated {datetime.now(timezone.utc):%d %b %Y} UTC", 13, "#858585"))
pieces.append("</svg>")
(ASSETS / "commit-history.svg").write_text("\n".join(pieces), encoding="utf-8")
print(f"Updated language index ({len(repos)} repos) and contribution history ({total_contributions} contributions)")
