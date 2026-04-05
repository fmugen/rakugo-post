"""
Note用ヘッダー画像（PNG 1280x670）を生成する。
フォント：Noto Serif CJK JP
"""

import re
import random
import cairosvg
from pathlib import Path

THEMES = {
    "night":   {"bg": "#0d1a2e", "accent": "#fdf3d8", "sub": "#a0b8c8", "label": "#c8a84a"},
    "rain":    {"bg": "#1a1208", "accent": "#f0d880", "sub": "#a09060", "label": "#c8a030"},
    "cosmos":  {"bg": "#0e0820", "accent": "#e0d0ff", "sub": "#8878b0", "label": "#a080e0"},
    "autumn":  {"bg": "#1a0e08", "accent": "#f8d8a0", "sub": "#c09060", "label": "#e8a040"},
    "winter":  {"bg": "#080c18", "accent": "#e8f0ff", "sub": "#8898b8", "label": "#a8b8d8"},
}

THEME_KEYWORDS = {
    "night":  ["芝浜", "夜", "月", "海", "浜", "船"],
    "rain":   ["雨", "道灌", "山吹", "梅雨", "傘"],
    "cosmos": ["死神", "神", "天", "星", "狸", "狐"],
    "autumn": ["文七", "人情", "子", "親", "長屋", "富久"],
    "winter": ["時そば", "そば", "雪", "寒", "初", "正月"],
}


def pick_theme(title: str) -> dict:
    for name, keywords in THEME_KEYWORDS.items():
        if any(kw in title for kw in keywords):
            return THEMES[name]
    return random.choice(list(THEMES.values()))


def _stars() -> str:
    pts = [(120,60,.7,1.2),(200,40,.5,.9),(340,80,.6,1.1),(480,30,.5,.8),
           (620,55,.6,1.3),(750,25,.5,.9),(900,70,.6,1.0),(1050,35,.5,1.2),
           (1150,65,.7,.8),(160,120,.4,.8),(420,100,.4,.7),(700,95,.5,1.0),
           (980,110,.4,.9),(1200,90,.4,.7)]
    return "\n  ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#c8d8f0" opacity="{op}"/>'
        for x, y, op, r in pts
    )


def _rain() -> str:
    lines = "\n    ".join(
        f'<line x1="{x}" y1="0" x2="{x-20}" y2="670"/>'
        for x in range(50, 1280, 70)
    )
    return f'<g stroke="#8090a0" stroke-width="0.6" opacity="0.18">\n    {lines}\n  </g>'


def build_svg(rakugo_title: str, series_label: str = "", subtitle: str = "", theme: dict = None) -> str:
    if theme is None:
        theme = pick_theme(rakugo_title)
    bg, accent, sub, label = theme["bg"], theme["accent"], theme["sub"], theme["label"]

    deco = _stars() if bg in ("#0d1a2e", "#080c18", "#0e0820") else _rain()

    sea = ""
    if bg == "#0d1a2e":
        sea = """
  <rect x="0" y="390" width="1280" height="280" fill="#0a2240"/>
  <path d="M0 420 Q160 408 320 420 Q480 432 640 420 Q800 408 960 420 Q1120 432 1280 420 L1280 670 L0 670Z" fill="#0c2a4a"/>
  <path d="M0 460 Q200 448 400 460 Q600 472 800 460 Q1000 448 1200 460 L1280 670 L0 670Z" fill="#0e3060"/>
  <path d="M0 395 Q200 385 500 392 Q700 397 900 388 Q1100 382 1280 390 L1280 415 Q1100 410 900 415 Q700 420 500 415 Q200 408 0 418Z" fill="#2a3a28"/>"""

    n = len(rakugo_title)
    fs = 92 if n <= 3 else 78 if n <= 5 else 62 if n <= 8 else 50
    font = "Noto Serif CJK JP"

    series_el = (
        f'<text x="270" y="74" font-family="\'{font}\', serif" font-size="17" '
        f'fill="{accent}" opacity="0.85" text-anchor="middle" letter-spacing="3">{series_label}</text>'
    ) if series_label else ""

    subtitle_el = (
        f'<text x="68" y="360" font-family="\'{font}\', serif" font-size="19" '
        f'fill="{sub}" letter-spacing="2" opacity="0.85">{subtitle}</text>'
    ) if subtitle else ""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 670" width="1280" height="670">
  <rect width="1280" height="670" fill="{bg}"/>
  {deco}
  {sea}
  <rect x="60" y="45" width="420" height="42" rx="3" fill="{accent}" opacity="0.10"/>
  {series_el}
  <text x="68" y="195" font-family="'{font}', serif" font-size="22" fill="{label}" letter-spacing="5" opacity="0.9">落語Note</text>
  <text x="68" y="285" font-family="'{font}', serif" font-size="{fs}" fill="{accent}" letter-spacing="6" font-weight="bold">{rakugo_title}</text>
  {subtitle_el}
</svg>"""


def generate_header_png(
    rakugo_title: str,
    series_label: str = "",
    subtitle: str = "",
    output_dir: str = "output",
    theme_name: str = None,
) -> str:
    Path(output_dir).mkdir(exist_ok=True)
    theme = THEMES.get(theme_name) if theme_name else pick_theme(rakugo_title)
    svg = build_svg(rakugo_title, series_label, subtitle, theme)
    safe = re.sub(r'[\\/*?:"<>|]', "", rakugo_title)
    png_path = Path(output_dir) / f"header_{safe}.png"
    cairosvg.svg2png(
        bytestring=svg.encode("utf-8"),
        write_to=str(png_path),
        output_width=1280,
        output_height=670,
    )
    print(f"  ヘッダー画像を生成: {png_path}")
    return str(png_path)
