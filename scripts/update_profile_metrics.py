"""Refresh transparent contribution, streak, and language graphics for the profile."""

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

url = f"https://github.com/users/{USER}/contributions"
with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
    html = response.read().decode("utf-8")
pattern = re.compile(r'<td[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"[^>]*></td>\s*<tool-tip[^>]*>(.*?)</tool-tip>', re.S)
days = []
for day, level, tip in pattern.findall(html):
    label = unescape(re.sub(r"<[^>]+>", "", tip))
    match = re.search(r"\b([\d,]+|No) contributions?\b", label)
    if not match:
        raise RuntimeError(f"Unrecognized contribution count for {day}")
    count = match.group(1)
    days.append((date.fromisoformat(day), int(level), 0 if count == "No" else int(count.replace(",", ""))))

days.sort()
one_day = timedelta(days=1)
if len(days) < 350 or any(right[0] - left[0] != one_day for left, right in zip(days, days[1:])):
    raise RuntimeError("Contribution calendar was incomplete; keeping existing graphic")

first_sunday = days[0][0] - timedelta(days=(days[0][0].weekday() + 1) % 7)
total_contributions = sum(count for _, _, count in days)
active_days = sum(count > 0 for _, _, count in days)
week_count = (days[-1][0] - first_sunday).days // 7 + 1


def streak_lengths(daily_counts):
    longest = run = 0
    previous_run = 0
    for _, _, count in daily_counts:
        previous_run = run
        run = run + 1 if count else 0
        longest = max(longest, run)

    # A zero on the latest calendar day still leaves the prior streak active.
    return run or previous_run, longest


def streak_panel(theme, foreground, muted, compact=False):
    width = 360 if compact else 760
    current, longest = streak_lengths(days)
    label = f"Current streak {current} days, longest streak {longest} days in the last 12 months"
    parts = start(width, 84, label)
    parts.append(f"<title>{escape(label)}</title>")
    parts.append(txt(0, 13, "STREAKS", 12, foreground, "bold"))
    parts.append(txt(width, 13, "LAST 12 MONTHS", 11, muted, anchor="end"))
    for x, count, heading in ((0, current, "CURRENT STREAK"), (width // 2, longest, "LONGEST STREAK")):
        unit = "day" if count == 1 else "days"
        parts.append(txt(x, 53, f"{count:,} {unit}", 29, foreground, "bold"))
        parts.append(txt(x+1, 73, heading, 11, muted, "bold"))
    layout = "mobile-" if compact else ""
    save(f"contribution-streaks-{layout}{theme}.svg", parts)


def language_panel(theme, shades, foreground, muted, compact=False):
    width, columns = (360, 2) if compact else (760, 3)
    rows = (len(top) + columns - 1) // columns
    label = "Language share by code bytes in public repositories"
    parts = start(width, 49 + rows * 22, label)
    parts.append(f"<title>{escape(label)}</title>")
    parts.append(txt(0, 13, "LANGUAGES", 12, foreground, "bold"))
    parts.append(txt(width, 13, "PUBLIC REPOS / CODE BYTES", 11, muted, anchor="end"))

    offset = 0
    column_width = (width + 22) / columns
    for index, ((name, value), shade) in enumerate(zip(top, shades)):
        end = offset + value
        x, right = round(offset * width / total_bytes, 2), round(end * width / total_bytes, 2)
        parts.append(f'<rect x="{x}" y="24" width="{right-x:.2f}" height="6" fill="{shade}"/>')
        offset = end
        row, col = divmod(index, columns)
        x, y = round(col * column_width, 2), 52 + row * 22
        parts.append(f'<rect x="{x}" y="{y-9}" width="8" height="8" rx="1" fill="{shade}"/>')
        visible_name = name if len(name) <= 20 else name[:19].rstrip() + "…"
        parts.append(txt(x+14, y-1, visible_name, 12, foreground, "bold"))
        parts.append(txt(round(x+column_width-22, 2), y-1, f"{value * 100 / total_bytes:.1f}%", 12, muted, anchor="end"))

    layout = "mobile-" if compact else ""
    save(f"language-share-{layout}{theme}.svg", parts)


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


for theme, colors, shades, foreground, muted in (
    ("dark", ("#282828", "#525252", "#828282", "#bcbcbc", "#f5f5f5"),
     ("#f5f5f5", "#c8c8c8", "#9b9b9b", "#777777", "#565656", "#3f3f3f"), "#f1f1f1", "#b5b5b5"),
    ("light", ("#e9e9e9", "#c6c6c6", "#969696", "#595959", "#202020"),
     ("#202020", "#494949", "#686868", "#909090", "#ababab", "#c6c6c6"), "#202020", "#595959"),
):
    for compact in (False, True):
        contribution_calendar(theme, colors, foreground, muted, compact)
        streak_panel(theme, foreground, muted, compact)
        language_panel(theme, shades, foreground, muted, compact)

current, longest = streak_lengths(days)
print(f"Updated {len(repos)}-repo language share, {total_contributions} contributions, "
      f"and {current}-day current / {longest}-day longest streak")
