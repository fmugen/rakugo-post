"""
落語Note自動投稿システム

使い方:
  uv run python main.py --setup      # WikipediaからDB構築（初回のみ）
  uv run python main.py --dry-run    # 記事生成のみ（Note投稿なし）
  uv run python main.py --run-once   # 1記事生成してNote下書き保存
  uv run python main.py --schedule   # 毎日定時自動実行
"""

import argparse
import json
import time
import yaml
import schedule
from pathlib import Path
from datetime import datetime

from src.wikipedia_fetcher import build_rakugo_db, load_rakugo_db, get_next_unused, mark_as_used
from src.article_generator import generate_article, save_article
from src.header_generator import generate_header_png
from src.note_poster import post_article


def load_config() -> dict:
    return yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))


def run_once(dry_run: bool = False):
    print(f"\n{'='*50}")
    print(f"実行開始: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print('='*50)

    config = load_config()

    # Step 1: 演目取得
    print("\n[1/4] 落語データ取得...")
    db = load_rakugo_db()
    if not db:
        return False
    target = get_next_unused(db)
    if not target:
        print("  全演目を使い切りました。DB内の used フラグをリセットしてください。")
        return False
    print(f"  対象: 「{target['title']}」")

    # Step 2: 記事生成
    print("\n[2/4] 記事生成（Claude API）...")
    article = generate_article(title=target["title"], synopsis=target["synopsis"])
    md_path = save_article(article)

    # Step 3: ヘッダー画像生成
    print("\n[3/4] ヘッダー画像生成...")
    header_path = generate_header_png(
        rakugo_title=target["title"],
        series_label="落語から学ぶ人生論",
        subtitle=f"古典落語「{target['title']}」から",
    )

    if dry_run:
        print(f"\n[DRY RUN] Note投稿はスキップしました")
        print(f"  記事: {md_path}")
        print(f"  画像: {header_path}")
        return True

    # Step 4: Note投稿
    print("\n[4/4] Note下書き保存...")
    success = post_article(
        title=article["title"],
        body=article["body"],
        header_image_path=header_path,
        tags=article["tags"],
        headless=config["note"]["headless"],
        auto_publish=config["note"]["auto_publish"],
    )

    if success:
        mark_as_used(db, target["title"])
        print(f"\n✓ 完了: 「{target['title']}」")

    return success


def main():
    parser = argparse.ArgumentParser(description="落語Note自動投稿システム")
    parser.add_argument("--setup",    action="store_true", help="WikipediaからDB構築（初回のみ）")
    parser.add_argument("--run-once", action="store_true", help="1記事を今すぐ実行")
    parser.add_argument("--dry-run",  action="store_true", help="生成のみ・Note投稿しない")
    parser.add_argument("--schedule", action="store_true", help="毎日定時自動実行")
    args = parser.parse_args()

    if args.setup:
        build_rakugo_db()
        return

    if args.dry_run:
        run_once(dry_run=True)
        return

    if args.run_once:
        run_once(dry_run=False)
        return

    if args.schedule:
        post_time = load_config()["note"]["post_time"]
        print(f"スケジューラー起動: 毎日 {post_time} に実行します（Ctrl+C で停止）")
        schedule.every().day.at(post_time).do(run_once)
        print(f"次回実行: {schedule.next_run()}")
        while True:
            schedule.run_pending()
            time.sleep(30)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
