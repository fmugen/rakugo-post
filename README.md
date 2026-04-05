# 落語Note自動投稿システム

古典落語のあらすじをWikipediaから取得し、Claude APIでじゅげむスタイルの記事を生成してNoteに投稿するシステムです。

## セットアップ

```powershell
# 1. パッケージインストール
uv sync

# 2. Playwrightブラウザインストール
uv run python -m playwright install chromium

# 3. .envを作成
copy .env.example .env
# .envを編集してAPIキーとNoteのログイン情報を記入

# 4. WikipediaからDB構築（初回のみ）
uv run python main.py --setup
```

## 使い方

```powershell
# 生成だけ確認（Note投稿なし）
uv run python main.py --dry-run

# 1記事実行
uv run python main.py --run-once

# 毎日09:00に自動実行
uv run python main.py --schedule
```

## ファイル構成

```
rakugo-note-bot/
├── pyproject.toml        # uv設定・依存パッケージ
├── main.py               # メインスクリプト
├── config.yaml           # 投稿設定
├── .env.example          # 環境変数テンプレート
├── prompts/
│   └── system_prompt.txt # Claude APIへの指示
├── src/
│   ├── wikipedia_fetcher.py  # Wikipedia APIから演目取得
│   ├── article_generator.py  # Claude APIで記事生成
│   ├── header_generator.py   # ヘッダー画像PNG生成
│   └── note_poster.py        # Playwrightでいい投稿
├── data/
│   ├── rakugo_db.json    # 演目DB（setup時に生成）
│   └── posted_log.json   # 投稿済み管理
└── output/               # 生成された記事・画像
```

## コスト

| 項目 | 費用 |
|---|---|
| Wikipedia API | 無料・APIキー不要 |
| Claude Haiku（1記事） | 約¥0.5以下 |
| ヘッダー画像生成 | 無料（ローカル処理） |
