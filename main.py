"""
main.py
落語Note自動投稿システム メインスクリプト

使い方:
  # DBを初回構築
  python main.py --setup

  # 記事を1件生成して下書き保存（今すぐ実行）
  python main.py --run-once

  # 毎日定時自動実行（デーモン起動）
  python main.py --schedule

  # 生成だけしてNote投稿はしない（確認用）
  python main.py --dry-run
"""

import argparse
import json
import time
import schedule
import yaml
from pathlib import Path
from datetime import datetime

from src.wikipedia_fetcher import (
    build_rakugo_db,
    load_rakugo_db,
    get_next_unused,
    mark_as_used,
)
from src.article_generator import generate_article, save_article
from src.header_generator import generate_header_png
from src.note_poster import post_article


def load_config(path: str = "config.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def run_once(dry_run: bool = False):
    """1記事分のパイプラインを実行する"""
    print(f"\n{'='*50}")
    print(f"落語Note生成開始: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print('='*50)

    config = load_config()

    # ① DBから未使用演目を取得
    print("\n[Step 1] 落語データ取得...")
    db = load_rakugo_db()
    if not db:
        print("  DBが空です。--setup を実行してください。")
        return False

    target = get_next_unused(db)
    if not target:
        print("  全演目を使い切りました！DBをリセットするか新しい演目を追加してください。")
        return False

    print(f"  対象演目: 「{target['title']}」")
    print(f"  あらすじ: {target['synopsis'][:80]}...")

    # ② 記事生成
    print("\n[Step 2] 記事生成（Claude API）...")
    article = generate_article(
        title=target["title"],
        synopsis=target["synopsis"],
    )
    md_path = save_article(article)

    # ③ ヘッダー画像生成
    print("\n[Step 3] ヘッダー画像生成...")
    header_path = generate_header_png(
        rakugo_title=target["title"],
        series_label="落語から学ぶ人生論",
        subtitle=f"古典落語「{target['title']}」から",
    )

    if dry_run:
        print("\n[DRY RUN] Note投稿はスキップしました")
        print(f"  記事ファイル: {md_path}")
        print(f"  ヘッダー画像: {header_path}")
        print(f"  記事タイトル: {article['title']}")
        return True

    # ④ Note投稿
    print("\n[Step 4] Note下書き保存...")
    success = post_article(
        title=article["title"],
        body=article["body"],
        header_image_path=header_path,
        tags=article["tags"],
        headless=config["note"]["headless"],
        auto_publish=config["note"]["auto_publish"],
    )

    if success:
        # ⑤ 使用済みフラグ
        mark_as_used(db, target["title"])
        print(f"\n✓ 完了: 「{target['title']}」を処理しました")

    return success


def main():
    parser = argparse.ArgumentParser(description="落語Note自動投稿システム")
    parser.add_argument("--setup",     action="store_true", help="WikipediaからDBを構築")
    parser.add_argument("--run-once",  action="store_true", help="1記事を今すぐ実行")
    parser.add_argument("--schedule",  action="store_true", help="毎日定時実行（デーモン）")
    parser.add_argument("--dry-run",   action="store_true", help="生成のみ・投稿しない")
    args = parser.parse_args()

    if args.setup:
        print("WikipediaからDBを構築します...")
        build_rakugo_db()
        return

    if args.run_once:
        run_once(dry_run=args.dry_run)
        return

    if args.dry_run:
        run_once(dry_run=True)
        return

    if args.schedule:
        config = load_config()
        post_time = config["note"]["post_time"]
        print(f"スケジューラー起動: 毎日 {post_time} に実行します")
        print("停止するには Ctrl+C を押してください\n")

        schedule.every().day.at(post_time).do(run_once)

        # 起動時に1回確認
        next_run = schedule.next_run()
        print(f"次回実行: {next_run}")

        while True:
            schedule.run_pending()
            time.sleep(30)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
