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
active_days = sum(count > 0 for _, _, count in days)
week_count = (days[-1][0] - first_sunday).days // 7 + 1


def contribution_calendar(theme, palette, foreground, muted, compact=False):
    width = 360 if compact else 760
    weeks_per_row = (week_count + 1) // 2 if compact else week_count
    row_starts = range(0, week_count, weeks_per_row)
    row_height = 119
    height = 80 + len(row_starts) * row_height
    label = f"{total_contributions:,} contributions across {active_days:,} active days in the last 12 months"
    parts = start(width, height, label)
    parts.append(f"<title>{escape(label)}</title>")
    parts.append(txt(0, 33, f"{total_contributions:,}", 34, foreground, "bold"))
    parts.append(txt(1, 51, "CONTRIBUTIONS", 11, foreground, "bold"))
    parts.append(txt(width, 25, "LAST 12 MONTHS", 12, muted, "bold", anchor="end"))
    parts.append(txt(width, 46, f"{active_days:,} ACTIVE DAYS", 12, muted, anchor="end"))

    grid_left = 34
    pitch = (width - grid_left - 2) / weeks_per_row
    cell = min(11, pitch - 2)
    for row, first_week in enumerate(row_starts):
        grid_top = 78 + row * row_height
        months = {}
        for weekday, label in ((1, "MON"), (3, "WED"), (5, "FRI")):
            parts.append(txt(0, grid_top + weekday * 13 + 8, label, 10, muted))

        for day, level, _ in days:
            week = (day - first_sunday).days // 7
            if not first_week <= week < first_week + weeks_per_row:
                continue
            weekday = (day.weekday() + 1) % 7
            x, y = grid_left + (week - first_week) * pitch, grid_top + weekday * 13
            parts.append(f'<rect x="{x:.2f}" y="{y}" width="{cell:.2f}" height="{cell:.2f}" rx="1" fill="{palette[level]}"/>')

            months.setdefault((day.year, day.month), (min(x, width - 26), day.strftime("%b").upper()))

        month_labels = list(months.values())
        if len(month_labels) > 1 and month_labels[1][0] - month_labels[0][0] < 25:
            # At a partial first month, give the next month's label room to fit.
            month_labels = month_labels[1:]
        for x, month in month_labels:
            parts.append(txt(f"{x:.2f}", grid_top - 8, month, 11, muted, "bold"))

    legend_x, legend_y = width - 134, height - 19
    parts.append(txt(legend_x, legend_y + 9, "LESS", 10, muted))
    for level, fill in enumerate(palette):
        x = legend_x + 32 + level * 13
        parts.append(f'<rect x="{x}" y="{legend_y}" width="10" height="10" rx="1" fill="{fill}"/>')
    parts.append(txt(width, legend_y + 9, "MORE", 10, muted, anchor="end"))
    layout = "halves" if compact else "year"
    save(f"contribution-calendar-{layout}-{theme}.svg", parts)


for theme, colors, foreground, muted in (
    ("dark", ("#282828", "#525252", "#828282", "#bcbcbc", "#f5f5f5"), "#f1f1f1", "#b5b5b5"),
    ("light", ("#e9e9e9", "#c6c6c6", "#969696", "#595959", "#202020"), "#202020", "#595959"),
):
    contribution_calendar(theme, colors, foreground, muted)
    contribution_calendar(theme, colors, foreground, muted, compact=True)

print(f"Updated {len(repos)}-repo language index and {total_contributions} contributions")
