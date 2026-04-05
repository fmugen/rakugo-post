"""
PlaywrightでNote.comに記事を下書き保存する。
Note公式APIは存在しないためブラウザ自動操作で実現する。
デフォルトは下書き保存のみ。公開は手動推奨。
"""

import os
import json
import time
import yaml
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
from dotenv import load_dotenv

load_dotenv()

COOKIE_FILE = ".note_cookies.json"


def _save_cookies(context):
    Path(COOKIE_FILE).write_text(json.dumps(context.cookies(), ensure_ascii=False, indent=2))
    print("  Cookie保存完了")


def _load_cookies(context) -> bool:
    if not Path(COOKIE_FILE).exists():
        return False
    context.add_cookies(json.loads(Path(COOKIE_FILE).read_text()))
    return True


def _login(page, email: str, password: str):
    print("  ログイン中...")
    page.goto("https://note.com/login")
    page.wait_for_load_state("networkidle")
    page.fill('input[name="email"]', email)
    time.sleep(0.3)
    page.fill('input[name="password"]', password)
    time.sleep(0.3)
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")
    time.sleep(2)
    if "login" in page.url:
        raise RuntimeError("ログイン失敗。.envのメールアドレス・パスワードを確認してください。")
    print("  ログイン成功")


def post_article(
    title: str,
    body: str,
    header_image_path: str,
    tags: list = None,
    headless: bool = False,
    auto_publish: bool = False,
) -> bool:
    email    = os.getenv("NOTE_EMAIL")
    password = os.getenv("NOTE_PASSWORD")
    if not email or not password:
        raise ValueError(".envにNOTE_EMAILとNOTE_PASSWORDを設定してください")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        )
        page = context.new_page()

        # Cookie再利用 or ログイン
        _load_cookies(context)
        page.goto("https://note.com")
        page.wait_for_load_state("networkidle")
        if page.locator('a[href*="/settings"]').count() == 0:
            _login(page, email, password)
            _save_cookies(context)

        # 新規記事ページ
        print("  新規記事ページを開いています...")
        page.goto("https://note.com/notes/new")
        page.wait_for_load_state("networkidle")
        time.sleep(2)

        # タイトル入力
        print("  タイトルを入力中...")
        try:
            sel = 'textarea[placeholder], [data-placeholder="タイトル"], h1[contenteditable]'
            page.wait_for_selector(sel, timeout=10000)
            page.locator(sel).first.fill(title)
        except PWTimeout:
            page.keyboard.type(title)
        time.sleep(0.5)

        # 本文入力（クリップボード経由で日本語文字化け回避）
        print("  本文を入力中...")
        try:
            page.wait_for_selector('.ql-editor', timeout=10000)
            page.locator('.ql-editor').first.click()
            page.evaluate(
                "document.execCommand('insertText', false, arguments[0])",
                body
            )
        except Exception as e:
            print(f"  本文入力エラー: {e}")
        time.sleep(1)

        # ヘッダー画像アップロード
        if header_image_path and Path(header_image_path).exists():
            print("  ヘッダー画像をアップロード中...")
            try:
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
            btn = page.locator('button:has-text("下書き保存"), button:has-text("保存")').first
            if btn.count() > 0:
                btn.click()
                time.sleep(2)
        except Exception as e:
            print(f"  保存エラー: {e}")

        # 自動公開（auto_publish=true のときのみ）
        if auto_publish:
            print("  公開中...")
            try:
                page.locator('button:has-text("公開"), button:has-text("投稿")').first.click()
                time.sleep(1)
                page.locator('button:has-text("公開する"), button:has-text("投稿する")').first.click()
                time.sleep(3)
                print("  公開完了")
            except Exception as e:
                print(f"  公開エラー: {e}")
        else:
            print("  ★ 下書き保存しました。Noteで内容を確認してから手動で公開してください。")
            if not headless:
                time.sleep(20)

        browser.close()
    return True
