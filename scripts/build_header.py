"""Builds the animated banner and the typing line used in README.md.

Run by hand after changing the text:
    python scripts/build_header.py
"""
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
NAME = "Saneed Ullah"
SUBTITLE = "Data Science Student @ FAST-NUCES | Data Engineering | Machine Learning"
LINES = [
    "Final-Year Data Science Student",
    "Building Data Pipelines and Warehouses",
    "Training Models on Satellite Images",
    "Turning Raw Data into Working Apps",
]


def banner():
    def wave(a, b, seconds, opacity):
        shape = "M0 {0}C150 {1} 290 {1} 440 {0}S730 {2} 880 {0}V231H0z"
        first, second = shape.format(190, a, b), shape.format(190, b, a)
        return (f'<path d="{first}" fill="#000" opacity="{opacity}"><animate attributeName="d" dur="{seconds}s" '
                f'repeatCount="indefinite" values="{first};{second};{first}" calcMode="spline" '
                f'keySplines=".4 0 .6 1;.4 0 .6 1" keyTimes="0;.5;1"/></path>')

    cut = "M0 0H880V{0}C730 {1} 590 {1} 440 {0}S150 {2} 0 {0}z"
    one, two = cut.format(205, 235, 175), cut.format(205, 175, 235)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 230" width="880" height="230" role="img" aria-label="{NAME}. {escape(SUBTITLE)}" font-family="Segoe UI, Helvetica, Arial, sans-serif" text-anchor="middle" fill="#FFFFFF">
<defs>
<linearGradient id="g"><stop offset="0" stop-color="#1D4ED8"/><stop offset=".45" stop-color="#7C3AED"/><stop offset=".8" stop-color="#C026A3"/><stop offset="1" stop-color="#F97316"/></linearGradient>
<clipPath id="c"><path d="{one}"><animate attributeName="d" dur="12s" repeatCount="indefinite" values="{one};{two};{one}" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1" keyTimes="0;.5;1"/></path></clipPath>
</defs>
<g clip-path="url(#c)"><rect width="880" height="230" fill="url(#g)"/>{wave(150, 215, 9, .10)}{wave(225, 165, 14, .10)}</g>
<text x="440" y="96" font-size="52" font-weight="700">{NAME}</text>
<text x="440" y="138" font-size="19" font-weight="600">{escape(SUBTITLE)}</text>
</svg>
'''


def typing():
    char, slot = 13.4, 4.0  # pixels per character, seconds per line
    total = slot * len(LINES)
    out = []
    for i, line in enumerate(LINES):
        n = len(line)
        left = (880 - n * char) / 2
        times, widths = [0.0], [0]
        for k in range(1, n + 1):  # type
            times.append(i * slot + 1.5 * k / n)
            widths.append(k)
        for k in range(n - 1, -1, -1):  # delete
            times.append(i * slot + 3.4 + 0.5 * (n - k) / n)
            widths.append(k)
        keys = ";".join(f"{t / total:.4f}" for t in times)

        def animate(attribute, values):
            return (f'<animate attributeName="{attribute}" dur="{total}s" repeatCount="indefinite" '
                    f'calcMode="discrete" keyTimes="{keys}" values="{values}"/>')

        # without animation support, the first line is simply shown
        shown = n * char if i == 0 else 0
        out.append(
            f'<clipPath id="l{i}"><rect x="{left:.1f}" y="0" width="{shown:.1f}" height="50">'
            + animate("width", ";".join(f"{w * char:.1f}" for w in widths)) + "</rect></clipPath>"
            f'<text x="{left:.1f}" y="32" textLength="{n * char:.1f}" clip-path="url(#l{i})">{escape(line)}</text>'
            f'<rect y="13" x="{left + shown:.1f}" width="2.5" height="24" opacity="0">'
            + animate("x", ";".join(f"{left + w * char + 2:.1f}" for w in widths))
            + animate("opacity", ";".join("1" if w else "0" for w in widths)) + "</rect>")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 50" width="880" height="50" role="img" '
            f'aria-label="{escape(". ".join(LINES))}" font-family="Consolas, Menlo, monospace" font-size="24" '
            'font-weight="700" fill="#8B5CF6">' + "".join(out) + "</svg>\n")


(ASSETS / "banner.svg").write_text(banner(), encoding="utf-8")
(ASSETS / "typing.svg").write_text(typing(), encoding="utf-8")
