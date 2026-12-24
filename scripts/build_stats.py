"""Builds assets/stats.json and the activity picture from public GitHub data.

Run daily by .github/workflows/stats.yml. Uses only the standard library.
"""
import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = "saneedkhani"
ASSETS = Path(__file__).resolve().parent.parent / "assets"

# Internship starter template: its Python code was written by the organisers.
STARTER_REPOS = {"ML-Internship", "flyrank-ml-internship"}
# Documents, notebook output and config files would drown the real code.
NOT_CODE = {"TeX", "BibTeX Style", "Jupyter Notebook", "Makefile", "Mako",
            "Batchfile", "Dockerfile"}


def get(url, **headers):
    headers["User-Agent"] = "profile-stats"
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def contributions():
    """Daily contributions of the last year, from the public profile calendar."""
    html = get(f"https://github.com/users/{USER}/contributions", **{"X-Requested-With": "XMLHttpRequest"})
    counts = {}
    for cell, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)<', html):
        number = re.match(r"\s*([\d,]+) contribution", text)
        counts[cell] = int(number.group(1).replace(",", "")) if number else 0
    days = []
    for tag in re.findall(r"<td[^>]*data-date[^>]*>", html):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        days.append([attr["data-date"], counts.get(attr["id"], 0), int(attr["data-level"])])
    if len(days) < 300:
        raise RuntimeError("the contribution calendar could not be read")
    return sorted(days)


def collect():
    repos = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed"))
    repos = [r for r in repos if not r["fork"] and r["name"] != USER]
    counted = [r for r in repos if r["name"] not in STARTER_REPOS]
    with ThreadPoolExecutor(8) as pool:
        per_repo = list(pool.map(lambda r: json.loads(get(r["languages_url"])), counted))
    languages = {}
    for langs in per_repo:
        for name, size in langs.items():
            if name not in NOT_CODE:
                languages[name] = languages.get(name, 0) + size
    total = sum(languages.values())
    days = contributions()
    return {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "repos": len(repos),
        "contributions": sum(d[1] for d in days),
        "active_days": sum(1 for d in days if d[1]),
        "languages": [[n, round(100 * s / total, 1)]
                      for n, s in sorted(languages.items(), key=lambda x: -x[1])],
        "recent": [{"name": r["name"], "url": r["html_url"], "language": r["language"],
                    "pushed": r["pushed_at"][:10]} for r in repos[:8]],
        "days": days,
    }


THEMES = {
    "light": {"muted": "#59636E", "line": "#D1D9E0", "blue": "#1D4ED8", "violet": "#7C3AED", "pink": "#C026A3"},
    "dark": {"muted": "#9198A1", "line": "#3D444D", "blue": "#7AA2FF", "violet": "#A78BFA", "pink": "#F472D0"},
}


def longest_streak(days):
    best = run = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def svg(s, c):
    """Three numbers side by side, with a ring around the middle one."""
    streak = longest_streak(s["days"])

    def block(x, y, value, label, size, color):
        return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="700" fill="{color}">{value}</text>'
                f'<text x="{x}" y="172" font-size="18" font-weight="600" fill="{color}">{escape(label)}</text>')

    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 210" width="880" height="210" role="img" '
            f'aria-label="{s["repos"]} public repositories, {s["contributions"]} contributions in the last year, '
            f'longest streak {streak} days" font-family="Segoe UI, Helvetica, Arial, sans-serif" text-anchor="middle">'
            f'<path d="M300 40V180M580 40V180" stroke="{c["line"]}" stroke-width="1.5"/>'
            f'<circle cx="440" cy="82" r="56" fill="none" stroke="{c["violet"]}" stroke-width="7"/>'
            + block(160, 102, s["repos"], "Public repositories", 44, c["blue"])
            + block(440, 95, s["contributions"], "Contributions", 38, c["violet"])
            + block(720, 102, streak, "Longest streak, days", 44, c["pink"])
            + f'<text x="440" y="196" font-size="15" fill="{c["muted"]}">in the last year</text></svg>\n')


if __name__ == "__main__":
    stats = collect()  # any failure stops here, so the last good files stay in place
    (ASSETS / "stats.json").write_text(json.dumps(stats, separators=(",", ":")), encoding="utf-8")
    for theme, colors in THEMES.items():
        (ASSETS / f"activity-{theme}.svg").write_text(svg(stats, colors), encoding="utf-8")
    print({k: v for k, v in stats.items() if k not in ("days", "recent")})
