# 落語Note自動投稿システム

古典落語のあらすじをWikipediaから取得し、Claude APIで「じゅげむスタイル」の人生論記事を生成して、Noteに自動投稿するシステムです。

## 構成

```
rakugo-note-bot/
├── main.py                  # メインスクリプト
├── config.yaml              # 設定ファイル
├── requirements.txt
├── .env.example             # 環境変数テンプレート
├── prompts/
│   └── system_prompt.txt    # Claude APIへのシステムプロンプト
├── src/
│   ├── wikipedia_fetcher.py # Wikipedia APIから演目取得
│   ├── article_generator.py # Claude APIで記事生成
│   ├── header_generator.py  # ヘッダー画像（PNG）生成
│   └── note_poster.py       # Playwright でNote投稿
├── data/
│   ├── rakugo_db.json       # 演目DB（初回setup時に生成）
│   └── posted_log.json      # 投稿済み管理
└── output/                  # 生成された記事・画像
```

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 環境変数の設定

```bash
cp .env.example .env
# .env を編集して APIキーとNoteのログイン情報を入力
```

`.env` の内容:
```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
NOTE_EMAIL=your@email.com
NOTE_PASSWORD=yourpassword
```

### 3. WikipediaからDB構築（初回のみ）

```bash
python main.py --setup
```

約50演目のあらすじを取得して `data/rakugo_db.json` に保存します。
Wikipedia APIは**無料・APIキー不要**です。

## 使い方

### 記事を1件生成してNoteに下書き保存

```bash
python main.py --run-once
```

### 生成だけ確認（Note投稿なし）

```bash
python main.py --dry-run
```

### 毎日09:00に自動実行（デーモン起動）

```bash
python main.py --schedule
```

`config.yaml` の `note.post_time` で時刻を変更できます。

## 設定

`config.yaml` で以下を調整できます：

| 設定 | 説明 | デフォルト |
|------|------|-----------|
| `article.model` | Claude モデル | claude-haiku-4-5 |
| `note.post_time` | 自動投稿時刻 | 09:00 |
| `note.headless` | ブラウザ非表示 | false |
| `note.auto_publish` | 自動公開 | false（推奨） |
| `style.cross_references` | 絡める参照先 | 神話・哲学・起業家 |

## Note投稿について

Note公式APIは存在しないため、Playwright（ブラウザ自動操作）を使用しています。

- **推奨**: `auto_publish: false`（下書き保存のみ）→ 手動で内容確認後に公開
- ログイン情報はCookieファイル（`.note_cookies.json`）に保存され2回目以降は再利用
- `.note_cookies.json` は `.gitignore` に含めてください

## コスト試算

| 項目 | 単価 | 1記事あたり |
|------|------|------------|
| Wikipedia API | 無料 | ¥0 |
| Claude Haiku | $0.8/MTok (入力) | 約¥0.3〜0.5 |
| ヘッダー画像生成 | ローカル処理 | ¥0 |

月30記事で約**¥10〜15**程度。

## ライセンス

MIT
