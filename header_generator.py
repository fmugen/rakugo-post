"""
header_generator.py
落語演目名からNote用ヘッダー画像（PNG 1280x670）を生成する。
フォント：Noto Serif CJK JP（サーバー/ローカルに存在するフォントのみ使用）
"""

import re
import random
import cairosvg
from pathlib import Path


# カラーテーマ（演目の雰囲気に合わせてランダム選択 or 指定）
THEMES = {
    "night": {
        "bg": "#0d1a2e",
        "accent": "#fdf3d8",
        "sub": "#a0b8c8",
        "label": "#c8a84a",
        "desc": "深夜・海・月",
    },
    "rain": {
        "bg": "#1a1208",
        "accent": "#f0d880",
        "sub": "#a09060",
        "label": "#c8a030",
        "desc": "雨・秋・侘び",
    },
    "cosmos": {
        "bg": "#0e0820",
        "accent": "#e0d0ff",
        "sub": "#8878b0",
        "label": "#a080e0",
        "desc": "神代・宇宙・紫",
    },
    "autumn": {
        "bg": "#1a0e08",
        "accent": "#f8d8a0",
        "sub": "#c09060",
        "label": "#e8a040",
        "desc": "秋・燈火・人情",
    },
    "winter": {
        "bg": "#080c18",
        "accent": "#e8f0ff",
        "sub": "#8898b8",
        "label": "#a8b8d8",
        "desc": "冬・雪・江戸",
    },
}

# 演目名からテーマを推定するキーワードマッピング
THEME_KEYWORDS = {
    "night": ["芝浜", "夜", "月", "海", "浜", "船"],
    "rain": ["雨", "道灌", "山吹", "梅雨", "傘"],
    "cosmos": ["死神", "神", "天", "星", "宇宙", "狸", "狐"],
    "autumn": ["文七", "人情", "子", "親", "長屋", "富久"],
    "winter": ["時そば", "そば", "雪", "寒", "初", "正月"],
}


def pick_theme(title: str) -> dict:
    """演目名からテーマを選ぶ（キーワードマッチ、なければランダム）"""
    for theme_name, keywords in THEME_KEYWORDS.items():
        if any(kw in title for kw in keywords):
            return THEMES[theme_name]
    return random.choice(list(THEMES.values()))


def _make_stars(count: int = 14) -> str:
    """ランダムな星を生成するSVGパーツ"""
    lines = []
    positions = [
        (120, 60), (200, 40), (340, 80), (480, 30), (620, 55),
        (750, 25), (900, 70), (1050, 35), (1150, 65), (160, 120),
        (420, 100), (700, 95), (980, 110), (1200, 90),
    ]
    opacities = [0.7, 0.5, 0.6, 0.5, 0.6, 0.5, 0.6, 0.5, 0.7, 0.4, 0.4, 0.5, 0.4, 0.4]
    radii    = [1.2, 0.9, 1.1, 0.8, 1.3, 0.9, 1.0, 1.2, 0.8, 0.8, 0.7, 1.0, 0.9, 0.7]
    for (cx, cy), op, r in zip(positions[:count], opacities[:count], radii[:count]):
        lines.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#c8d8f0" opacity="{op}"/>'
        )
    return "\n  ".join(lines)


def _make_rain_lines() -> str:
    """雨線を生成するSVGパーツ"""
    xs = list(range(50, 1280, 70))
    lines = []
    for x in xs:
        x2 = x - 20
        lines.append(f'<line x1="{x}" y1="0" x2="{x2}" y2="670"/>')
    return (
        f'<g stroke="#8090a0" stroke-width="0.6" opacity="0.18">\n    '
        + "\n    ".join(lines)
        + "\n  </g>"
    )


def build_svg(
    rakugo_title: str,
    series_label: str = "",
    subtitle: str = "",
    theme: dict = None,
) -> str:
    """SVG文字列を生成する"""
    if theme is None:
        theme = pick_theme(rakugo_title)

    bg      = theme["bg"]
    accent  = theme["accent"]
    sub     = theme["sub"]
    label   = theme["label"]

    # 装飾パーツを選択
    is_dark_night = bg in ("#0d1a2e", "#080c18", "#0e0820")
    decorations = _make_stars() if is_dark_night else _make_rain_lines()

    # 海の波（夜テーマのみ）
    sea_layers = ""
    if bg == "#0d1a2e":
        sea_layers = """
  <rect x="0" y="390" width="1280" height="280" fill="#0a2240"/>
  <path d="M0 420 Q160 408 320 420 Q480 432 640 420 Q800 408 960 420 Q1120 432 1280 420 L1280 670 L0 670Z" fill="#0c2a4a"/>
  <path d="M0 460 Q200 448 400 460 Q600 472 800 460 Q1000 448 1200 460 L1280 460 L1280 670 L0 670Z" fill="#0e3060"/>
  <path d="M0 395 Q200 385 500 392 Q700 397 900 388 Q1100 382 1280 390 L1280 415 Q1100 410 900 415 Q700 420 500 415 Q200 408 0 418Z" fill="#2a3a28"/>"""

    # タイトルフォントサイズ（文字数で調整）
    title_len = len(rakugo_title)
    if title_len <= 3:
        title_fs = 92
    elif title_len <= 5:
        title_fs = 78
    elif title_len <= 8:
        title_fs = 62
    else:
        title_fs = 50

    font = "Noto Serif CJK JP"
    series_line = (
        f'<text x="270" y="74" font-family="\'{font}\', serif" font-size="17" '
        f'fill="{accent}" opacity="0.85" text-anchor="middle" letter-spacing="3">'
        f'{series_label}</text>'
    ) if series_label else ""

    subtitle_line = (
        f'<text x="68" y="360" font-family="\'{font}\', serif" font-size="19" '
        f'fill="{sub}" letter-spacing="2" opacity="0.85">'
        f'{subtitle}</text>'
    ) if subtitle else ""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 670" width="1280" height="670">
  <rect width="1280" height="670" fill="{bg}"/>
  {decorations}
  {sea_layers}
  <rect x="60" y="45" width="420" height="42" rx="3" fill="{accent}" opacity="0.10"/>
  {series_line}
  <text x="68" y="195" font-family="'{font}', serif" font-size="22" fill="{label}" letter-spacing="5" opacity="0.9">落語Note</text>
  <text x="68" y="{265 + max(0, (5 - title_len) * 4)}" font-family="'{font}', serif" font-size="{title_fs}" fill="{accent}" letter-spacing="6" font-weight="bold">{rakugo_title}</text>
  {subtitle_line}
</svg>"""
    return svg


def generate_header_png(
    rakugo_title: str,
    series_label: str = "",
    subtitle: str = "",
    output_dir: str = "output",
    theme_name: str = None,
) -> str:
    """
    ヘッダーPNGを生成してパスを返す。

    Args:
        rakugo_title: 落語演目名（例: "芝浜"）
        series_label: シリーズ名（例: "正解なんざ、はじめからありゃしない"）
        subtitle:     サブタイトル（例: "芝浜で拾った財布の話から、人生の正解を考える"）
        output_dir:   出力ディレクトリ
        theme_name:   テーマ名（None=自動選択）

    Returns:
        生成されたPNGのパス
    """
    out = Path(output_dir)
    out.mkdir(exist_ok=True)

    theme = THEMES.get(theme_name) if theme_name else pick_theme(rakugo_title)
    svg_str = build_svg(rakugo_title, series_label, subtitle, theme)

    safe_name = re.sub(r'[\\/*?:"<>|]', "", rakugo_title)
    png_path = out / f"header_{safe_name}.png"

    cairosvg.svg2png(
        bytestring=svg_str.encode("utf-8"),
        write_to=str(png_path),
        output_width=1280,
        output_height=670,
    )
    print(f"  ヘッダー画像を生成: {png_path}")
    return str(png_path)
