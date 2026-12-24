"""Builds assets/stats.json and the stats cards from public GitHub data.

Run daily by .github/workflows/stats.yml. Uses only the standard library.
"""
import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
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
    "light": {"bg": "#FFFFFF", "line": "#CBD6CE", "text": "#14201A", "muted": "#526058", "green": "#14663F",
              "levels": ["#E3EAE5", "#A9D3B8", "#62AE80", "#2B8355", "#0E4C2F"]},
    "dark": {"bg": "#151D18", "line": "#34433A", "text": "#EEF4F0", "muted": "#A9B8AE", "green": "#6FCB97",
             "levels": ["#243029", "#24553A", "#2F7D52", "#4FAE78", "#9BE3B8"]},
}


def svg(s, c):
    """One card: headline numbers, language bars and the contribution calendar."""
    out = []

    def text(x, y, value, size, fill, extra=""):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(value))}</text>')

    tiles = [(s["repos"], "public repositories"), (s["contributions"], "contributions, last year"),
             (s["active_days"], "active days, last year"), (len(s["languages"]), "languages used")]
    for i, (value, label) in enumerate(tiles):
        x = 32 + i * 212
        text(x, 66, value, 40, c["green"], 'font-weight="700"')
        text(x, 92, label, 16, c["muted"])
    text(32, 142, "Languages, by share of code", 18, c["text"], 'font-weight="700"')
    top = s["languages"][:5]
    for i, (name, share) in enumerate(top):
        y = 172 + i * 27
        text(32, y, name, 16, c["text"])
        width = max(4, 560 * share / top[0][1])
        out.append(f'<rect x="140" y="{y - 12}" width="{width:.1f}" height="14" rx="3" fill="{c["green"]}"/>')
        text(f"{150 + width:.1f}", y, f"{share}%", 16, c["muted"])
    text(32, 330, "Contributions, last 12 months", 18, c["text"], 'font-weight="700"')
    first = date.fromisoformat(s["days"][0][0])
    for day, _, level in s["days"]:
        n = (date.fromisoformat(day) - first).days
        out.append(f'<rect x="{32 + n // 7 * 15.5:.1f}" y="{346 + n % 7 * 15}" width="12" height="12" '
                   f'rx="2" fill="{c["levels"][level]}"/>')
    text(32, 476, f"Updated {s['updated']}", 15, c["muted"])
    label = f"{s['repos']} public repositories, {s['contributions']} contributions in the last year"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 496" width="880" height="496" role="img" '
            f'aria-label="{label}" font-family="Segoe UI, Helvetica, Arial, sans-serif">'
            f'<rect x=".5" y=".5" width="879" height="495" rx="12" fill="{c["bg"]}" stroke="{c["line"]}"/>'
            + "".join(out) + "</svg>\n")


if __name__ == "__main__":
    stats = collect()  # any failure stops here, so the last good files stay in place
    (ASSETS / "stats.json").write_text(json.dumps(stats, separators=(",", ":")), encoding="utf-8")
    for theme, colors in THEMES.items():
        (ASSETS / f"stats-{theme}.svg").write_text(svg(stats, colors), encoding="utf-8")
    print({k: v for k, v in stats.items() if k not in ("days", "recent")})
