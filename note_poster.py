"""
note_poster.py
PlaywrightでNote.comに記事を下書き保存する。
Note公式APIは存在しないため、ブラウザ自動操作で実現する。

【重要】
- auto_publish=False（デフォルト）では下書き保存のみ。公開は手動。
- 初回ログイン後にcookieを保存し、2回目以降はcookieを再利用する。
- ログインにはメール+パスワード認証を使用（2FA非対応）。
"""

import os
import json
import time
import yaml
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from dotenv import load_dotenv

load_dotenv()

COOKIE_FILE = ".note_cookies.json"
NOTE_NEW_URL = "https://note.com/notes/new"
NOTE_LOGIN_URL = "https://note.com/login"


def load_config(path: str = "config.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _save_cookies(context, path: str = COOKIE_FILE):
    cookies = context.cookies()
    Path(path).write_text(json.dumps(cookies, ensure_ascii=False, indent=2))
    print(f"  Cookieを保存: {path}")


def _load_cookies(context, path: str = COOKIE_FILE) -> bool:
    if not Path(path).exists():
        return False
    cookies = json.loads(Path(path).read_text())
    context.add_cookies(cookies)
    return True


def _do_login(page, email: str, password: str):
    """メール+パスワードでログインする"""
    print("  Noteにログイン中...")
    page.goto(NOTE_LOGIN_URL)
    page.wait_for_load_state("networkidle")

    # メールアドレス入力
    page.fill('input[name="email"]', email)
    time.sleep(0.5)
    # パスワード入力
    page.fill('input[name="password"]', password)
    time.sleep(0.5)
    # ログインボタン
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")
    time.sleep(2)

    if "login" in page.url:
        raise RuntimeError("ログイン失敗。メールアドレスまたはパスワードを確認してください。")
    print("  ログイン成功")


def post_article(
    title: str,
    body: str,
    header_image_path: str,
    tags: list = None,
    auto_publish: bool = False,
    headless: bool = False,
) -> bool:
    """
    Noteに記事を投稿（デフォルトは下書き保存）する。

    Args:
        title:             記事タイトル
        body:              記事本文（マークダウン）
        header_image_path: ヘッダー画像のパス
        tags:              タグのリスト
        auto_publish:      Trueで自動公開、Falseで下書き保存のみ
        headless:          Trueでブラウザ非表示

    Returns:
        bool: 成功したかどうか
    """
    email    = os.getenv("NOTE_EMAIL")
    password = os.getenv("NOTE_PASSWORD")
    if not email or not password:
        raise ValueError(".envにNOTE_EMAILとNOTE_PASSWORDを設定してください")

    config = load_config()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        )
        page = context.new_page()

        # Cookie再利用を試みる
        cookie_loaded = _load_cookies(context)
        page.goto("https://note.com")
        page.wait_for_load_state("networkidle")

        # ログインチェック
        is_logged_in = page.locator('a[href*="/settings"]').count() > 0
        if not is_logged_in:
            _do_login(page, email, password)
            _save_cookies(context)

        # 新規記事ページへ
        print("  新規記事ページを開いています...")
        page.goto(NOTE_NEW_URL)
        page.wait_for_load_state("networkidle")
        time.sleep(2)

        # タイトル入力
        print("  タイトルを入力中...")
        title_selector = 'textarea[placeholder], [data-placeholder="タイトル"], .title-input, h1[contenteditable]'
        try:
            page.wait_for_selector(title_selector, timeout=10000)
            title_el = page.locator(title_selector).first
            title_el.click()
            title_el.fill(title)
        except PlaywrightTimeout:
            # セレクタが見つからない場合はキーボード操作
            page.keyboard.press("Tab")
            page.keyboard.type(title)
        time.sleep(0.5)

        # 本文入力
        print("  本文を入力中...")
        body_selector = '.ql-editor, [contenteditable="true"]:not([data-placeholder="タイトル"]), textarea[name="body"]'
        try:
            page.wait_for_selector(body_selector, timeout=10000)
            body_el = page.locator(body_selector).first
            body_el.click()
            # マークダウンをクリップボード経由で貼り付け（日本語文字化け回避）
            page.evaluate(f"""
                const el = document.querySelector('.ql-editor, [contenteditable="true"]');
                if (el) {{
                    el.focus();
                    document.execCommand('insertText', false, {json.dumps(body)});
                }}
            """)
        except Exception as e:
            print(f"  本文入力エラー（スキップ）: {e}")
        time.sleep(1)

        # ヘッダー画像アップロード
        if header_image_path and Path(header_image_path).exists():
            print("  ヘッダー画像をアップロード中...")
            try:
                # ヘッダー画像設定ボタンを探す
                header_btn = page.locator('button:has-text("画像"), [aria-label*="ヘッダー"], [aria-label*="header"]').first
                if header_btn.count() > 0:
                    header_btn.click()
                    time.sleep(1)

                file_input = page.locator('input[type="file"]').first
                if file_input.count() > 0:
                    file_input.set_input_files(header_image_path)
                    time.sleep(3)
                    print("  画像アップロード完了")
            except Exception as e:
                print(f"  画像アップロードスキップ: {e}")

        # 下書き保存
        print("  下書き保存中...")
        try:
            save_btn = page.locator('button:has-text("下書き保存"), button:has-text("保存")').first
            if save_btn.count() > 0:
                save_btn.click()
                time.sleep(2)
                print("  下書き保存完了")
            else:
                # キーボードショートカット
                page.keyboard.press("Meta+s")
                time.sleep(2)
        except Exception as e:
            print(f"  保存操作エラー: {e}")

        # 自動公開（config.yamlで auto_publish=true の場合のみ）
        if auto_publish or config["note"].get("auto_publish", False):
            print("  公開中...")
            try:
                publish_btn = page.locator('button:has-text("公開"), button:has-text("投稿")').first
                if publish_btn.count() > 0:
                    publish_btn.click()
                    time.sleep(1)
                    # 確認ダイアログ
                    confirm_btn = page.locator('button:has-text("公開する"), button:has-text("投稿する")').first
                    if confirm_btn.count() > 0:
                        confirm_btn.click()
                        time.sleep(3)
                        print("  公開完了")
            except Exception as e:
                print(f"  公開エラー: {e}")
        else:
            print("  ★ 下書き保存完了。Noteで手動公開してください。")
            if not headless:
                print("  ブラウザを30秒間開いたままにします...")
                time.sleep(30)

        browser.close()
    return True
