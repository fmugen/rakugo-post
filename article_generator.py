"""
article_generator.py
Claude APIを使ってじゅげむスタイルの落語Note記事を生成する。
"""

import os
import re
import yaml
from pathlib import Path
import anthropic
from dotenv import load_dotenv

load_dotenv()


def load_config(path: str = "config.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def load_system_prompt(path: str = "prompts/system_prompt.txt") -> str:
    return Path(path).read_text(encoding="utf-8")


def build_user_prompt(title: str, synopsis: str, config: dict) -> str:
    refs = "、".join(config["style"]["cross_references"])
    return f"""
以下の落語演目を題材に、じゅげむスタイルのNote記事を書いてください。

【演目名】
{title}

【Wikipediaのあらすじ・解説】
{synopsis}

【記事に組み込む接続先（1〜2つ選んでください）】
{refs}

【出力形式】
- 記事タイトル（# で始める）
- 本文（落語語り口、マークダウン形式）
- 末尾にハッシュタグ（#落語 #{title} #人生論 #じゅげむ 等）

では、高座の幕が上がります。
""".strip()


def generate_article(
    title: str,
    synopsis: str,
    config_path: str = "config.yaml",
    system_prompt_path: str = "prompts/system_prompt.txt",
) -> dict:
    """
    落語演目からじゅげむスタイルの記事を生成する。

    Returns:
        {
            "title": str,          # 記事タイトル（生成されたもの）
            "body": str,           # 記事本文（マークダウン）
            "rakugo_title": str,   # 元の落語演目名
            "tags": list[str],     # 抽出されたタグ
        }
    """
    config = load_config(config_path)
    system_prompt = load_system_prompt(system_prompt_path)
    user_prompt = build_user_prompt(title, synopsis, config)

    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print(f"  Claude APIで「{title}」の記事を生成中...")
    message = client.messages.create(
        model=config["article"]["model"],
        max_tokens=config["article"]["max_tokens"],
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    full_text = message.content[0].text

    # タイトルを抽出（最初の # 行）
    article_title = title  # フォールバック
    title_match = re.search(r"^#\s+(.+)$", full_text, re.MULTILINE)
    if title_match:
        article_title = title_match.group(1).strip()

    # タグを抽出
    tags = re.findall(r"#(\S+)", full_text)
    # configのデフォルトタグも追加
    tags = list(set(tags + config["note"]["tags"]))

    print(f"  生成完了: {len(full_text)}字")
    return {
        "title": article_title,
        "body": full_text,
        "rakugo_title": title,
        "tags": tags,
    }


def save_article(article: dict, output_dir: str = "output") -> str:
    """記事をMarkdownファイルとして保存する"""
    out = Path(output_dir)
    out.mkdir(exist_ok=True)

    safe_name = re.sub(r'[\\/*?:"<>|]', "", article["rakugo_title"])
    filepath = out / f"{safe_name}.md"
    filepath.write_text(article["body"], encoding="utf-8")
    print(f"  記事を保存: {filepath}")
    return str(filepath)
