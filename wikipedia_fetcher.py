"""
wikipedia_fetcher.py
Wikipedia APIから古典落語の演目リストとあらすじを取得する。
Wikipedia APIは完全無料・APIキー不要。
"""

import re
import json
import time
import requests
from pathlib import Path


WIKI_API = "https://ja.wikipedia.org/w/api.php"

# 落語演目の候補リスト（Wikipedia「古典落語の演目一覧」から主要なものを厳選）
# APIで一覧ページを取得した上でさらに詳細を引く
RAKUGO_SEEDS = [
    "芝浜", "道灌", "時そば", "饅頭こわい", "長屋の花見",
    "らくだ", "文七元結", "子別れ", "柳田格之進", "死神",
    "三枚起請", "文違い", "品川心中", "火焔太鼓", "富久",
    "藪入り", "居残り佐平次", "明烏", "お直し", "人情八百屋",
    "唐茄子屋政談", "幾代餅", "鰻の幇間", "替わり目", "試し酒",
    "粗忽長屋", "粗忽の釘", "転失気", "初天神", "平林",
    "寿限無", "桃太郎", "金明竹", "青菜", "夏の医者",
    "宗論", "妾馬", "百川", "お血脈", "抜け雀",
    "笠碁", "碁どろ", "だくだく", "ぞろぞろ", "狸賽",
]


def fetch_page_extract(title: str, retries: int = 3) -> dict:
    """Wikipedia APIでページの概要テキストを取得する"""
    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts|categories",
        "exintro": True,
        "explaintext": True,
        "format": "json",
        "utf8": 1,
    }
    for attempt in range(retries):
        try:
            res = requests.get(WIKI_API, params=params, timeout=10)
            res.raise_for_status()
            data = res.json()
            pages = data["query"]["pages"]
            page = next(iter(pages.values()))

            if "missing" in page:
                return {"title": title, "found": False, "extract": ""}

            extract = page.get("extract", "").strip()
            # 短すぎるものは除外（あらすじが取れていない）
            if len(extract) < 100:
                return {"title": title, "found": False, "extract": extract}

            return {
                "title": title,
                "found": True,
                "extract": extract[:1500],  # 長すぎる場合は先頭1500字
                "wiki_url": f"https://ja.wikipedia.org/wiki/{title}",
            }
        except requests.RequestException as e:
            print(f"  リトライ {attempt + 1}/{retries}: {title} ({e})")
            time.sleep(2 ** attempt)

    return {"title": title, "found": False, "extract": ""}


def build_rakugo_db(output_path: str = "data/rakugo_db.json") -> list:
    """
    演目リストをWikipediaから取得してJSONに保存する。
    初回のみ実行すればよい。
    """
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    results = []
    print(f"Wikipedia APIから{len(RAKUGO_SEEDS)}演目を取得します...")

    for i, title in enumerate(RAKUGO_SEEDS, 1):
        print(f"  [{i:02d}/{len(RAKUGO_SEEDS)}] {title} を取得中...")
        info = fetch_page_extract(title)

        if info["found"]:
            results.append({
                "title": title,
                "synopsis": info["extract"],
                "wiki_url": info["wiki_url"],
                "used": False,
            })
            print(f"    OK: {len(info['extract'])}字取得")
        else:
            print(f"    SKIP: 情報不足")

        time.sleep(0.5)  # Wikipedia APIへの配慮（レート制限回避）

    output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print(f"\n完了: {len(results)}演目を {output_path} に保存しました")
    return results


def load_rakugo_db(path: str = "data/rakugo_db.json") -> list:
    """保存済みDBを読み込む"""
    p = Path(path)
    if not p.exists():
        print("rakugo_db.json が見つかりません。build_rakugo_db() を実行してください。")
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def get_next_unused(db: list) -> dict | None:
    """未使用の演目を1件返す"""
    unused = [r for r in db if not r.get("used", False)]
    return unused[0] if unused else None


def mark_as_used(db: list, title: str, path: str = "data/rakugo_db.json"):
    """使用済みフラグを立てて保存"""
    for item in db:
        if item["title"] == title:
            item["used"] = True
    Path(path).write_text(
        json.dumps(db, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
