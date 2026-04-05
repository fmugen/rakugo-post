"""
Wikipedia APIから古典落語の演目リストとあらすじを取得する。
無料・APIキー不要。
"""

import re
import json
import time
import requests
from pathlib import Path

WIKI_API = "https://ja.wikipedia.org/w/api.php"

RAKUGO_SEEDS = [
    "芝浜", "道灌", "時そば", "饅頭こわい", "長屋の花見",
    "らくだ", "文七元結", "子別れ", "柳田格之進", "死神",
    "三枚起請", "文違い", "品川心中", "火焔太鼓", "富久",
    "藪入り", "居残り佐平次", "明烏", "替わり目", "試し酒",
    "粗忽長屋", "粗忽の釘", "転失気", "初天神", "平林",
    "寿限無", "桃太郎", "金明竹", "青菜", "夏の医者",
    "宗論", "妾馬", "百川", "お血脈", "抜け雀",
    "笠碁", "だくだく", "ぞろぞろ", "狸賽", "唐茄子屋政談",
    "幾代餅", "鰻の幇間", "人情八百屋", "お直し", "藁人形",
]


def fetch_page_extract(title: str, retries: int = 3) -> dict:
    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts",
        "exintro": True,
        "explaintext": True,
        "format": "json",
        "utf8": 1,
    }
    for attempt in range(retries):
        try:
            res = requests.get(WIKI_API, params=params, timeout=10)
            res.raise_for_status()
            pages = res.json()["query"]["pages"]
            page = next(iter(pages.values()))
            if "missing" in page:
                return {"title": title, "found": False, "extract": ""}
            extract = page.get("extract", "").strip()
            if len(extract) < 100:
                return {"title": title, "found": False, "extract": ""}
            return {
                "title": title,
                "found": True,
                "extract": extract[:1500],
                "wiki_url": f"https://ja.wikipedia.org/wiki/{title}",
            }
        except requests.RequestException as e:
            print(f"  リトライ {attempt + 1}/{retries}: {title} ({e})")
            time.sleep(2 ** attempt)
    return {"title": title, "found": False, "extract": ""}


def build_rakugo_db(output_path: str = "data/rakugo_db.json") -> list:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    results = []
    print(f"Wikipedia APIから{len(RAKUGO_SEEDS)}演目を取得します...")
    for i, title in enumerate(RAKUGO_SEEDS, 1):
        print(f"  [{i:02d}/{len(RAKUGO_SEEDS)}] {title}...")
        info = fetch_page_extract(title)
        if info["found"]:
            results.append({
                "title": title,
                "synopsis": info["extract"],
                "wiki_url": info["wiki_url"],
                "used": False,
            })
            print(f"    OK ({len(info['extract'])}字)")
        else:
            print(f"    SKIP")
        time.sleep(0.5)
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n完了: {len(results)}演目を {output_path} に保存しました")
    return results


def load_rakugo_db(path: str = "data/rakugo_db.json") -> list:
    p = Path(path)
    if not p.exists():
        print("rakugo_db.json がありません。python main.py --setup を実行してください。")
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def get_next_unused(db: list) -> dict | None:
    unused = [r for r in db if not r.get("used", False)]
    return unused[0] if unused else None


def mark_as_used(db: list, title: str, path: str = "data/rakugo_db.json"):
    for item in db:
        if item["title"] == title:
            item["used"] = True
    Path(path).write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
