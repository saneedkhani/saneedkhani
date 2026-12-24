"""Builds the banner, buttons and project cards used in README.md.

Run by hand after changing the text or a picture in assets/img:
    python scripts/build_cards.py
"""
import base64
import textwrap
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = 'font-family="Segoe UI, Helvetica, Arial, sans-serif"'
THEMES = {
    "light": {"bg": "#FFFFFF", "soft": "#EFF4F0", "line": "#CBD6CE", "text": "#14201A", "muted": "#526058", "green": "#14663F"},
    "dark": {"bg": "#151D18", "soft": "#18241D", "line": "#34433A", "text": "#EEF4F0", "muted": "#A9B8AE", "green": "#6FCB97"},
}
CARDS = [  # file, picture, title, text (at most three lines), tools
    ("meshjoin", "meshjoin.svg", "MeshJoin Platform", "Streams 541,909 sales rows into a MySQL warehouse in 5.4 minutes.", "Python, MySQL, DuckDB, Docker"),
    ("geocrop", "geocrop.jpg", "GeoCrop", "Turns satellite images into live crop maps. Final-year team project.", "FastAPI, React, PostGIS, Docker"),
    ("brma", "brma.jpg", "BRMA", "Research on removing poisoned data from intrusion detection models.", "Python, federated learning"),
    ("crop-type", "crop-type.jpg", "Crop-Type Model", "Six deep learning models compared on 34 crop classes.", "PyTorch, Optuna"),
    ("shopwave", "shopwave.jpg", "ShopWave", "Online store with a staff dashboard, REST API and 55 tests.", "Django, REST Framework"),
    ("heartbeat", "heartbeat.jpg", "Heartbeat to Heatmap", "Clustering, ensembles and neural networks on heart data.", "scikit-learn, XGBoost, SHAP"),
]


def picture(name, x, y, w, h):
    if name.endswith(".svg"):
        inner = (ASSETS / "img" / name).read_text(encoding="utf-8")
        return inner.replace("<svg ", f'<svg x="{x}" y="{y}" width="{w}" height="{h}" ', 1)
    data = base64.b64encode((ASSETS / "img" / name).read_bytes()).decode()
    return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMin slice" '
            f'href="data:image/jpeg;base64,{data}"/>')


def svg(w, h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{escape(label)}" {FONT}>{body}</svg>\n')


def card(c, pic, title, text, tools):
    lines = textwrap.wrap(text, 40)
    body = (f'<clipPath id="c"><path d="M1 13Q1 1 13 1H387Q399 1 399 13V250H1z"/></clipPath>'
            f'<rect x="1" y="1" width="398" height="378" rx="12" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
            f'<g clip-path="url(#c)">{picture(pic, 0, 0, 400, 250)}</g>'
            f'<path d="M1 250H399" stroke="{c["line"]}"/>'
            f'<text x="20" y="286" font-size="24" font-weight="700" fill="{c["text"]}">{escape(title)}</text>')
    for i, line in enumerate(lines):
        body += f'<text x="20" y="{313 + 22 * i}" font-size="17" fill="{c["muted"]}">{escape(line)}</text>'
    body += f'<text x="20" y="364" font-size="16" font-weight="600" fill="{c["green"]}">{escape(tools)}</text>'
    return svg(400, 380, f"{title}. {text}", body)


def banner(c):
    body = (f'<clipPath id="b"><rect width="880" height="300" rx="14"/></clipPath><g clip-path="url(#b)">'
            f'<rect width="880" height="300" fill="{c["soft"]}"/>'
            f'<clipPath id="m"><path d="M620 0H880V300H540z"/></clipPath>'
            f'<g clip-path="url(#m)">{picture("banner-map.jpg", 500, 0, 480, 300)}</g></g>'
            f'<text x="44" y="122" font-size="62" font-weight="700" fill="{c["text"]}">Saneed Ullah</text>'
            f'<text x="46" y="170" font-size="27" font-weight="600" fill="{c["green"]}">Data engineering and machine learning</text>'
            f'<text x="46" y="212" font-size="21" fill="{c["muted"]}">Final-year Data Science student</text>'
            f'<text x="46" y="241" font-size="21" fill="{c["muted"]}">FAST-NUCES Islamabad</text>')
    return svg(880, 300, "Saneed Ullah. Data engineering and machine learning.", body)


def button(c, label, filled):
    fill, ink = (c["green"], c["bg"]) if filled else (c["bg"], c["text"])
    return svg(150, 44, label,
               f'<rect x="1" y="1" width="148" height="42" rx="21" fill="{fill}" stroke="{c["green"]}" stroke-width="1.5"/>'
               f'<text x="75" y="28" font-size="17" font-weight="600" text-anchor="middle" fill="{ink}">{label}</text>')


for theme, colors in THEMES.items():
    out = {"banner": banner(colors)}
    out |= {f"card-{key}": card(colors, *rest) for key, *rest in CARDS}
    for i, label in enumerate(["Website", "Projects", "Skills", "LinkedIn"]):
        out[f"button-{label.lower()}"] = button(colors, label, i == 0)
    for name, content in out.items():
        (ASSETS / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")
