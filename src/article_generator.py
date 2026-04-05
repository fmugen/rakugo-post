"""
Claude APIを使ってじゅげむスタイルの落語Note記事を生成する。
"""

import os
import re
import yaml
import anthropic
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def load_config(path: str = "config.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def load_system_prompt(path: str = "prompts/system_prompt.txt") -> str:
    return Path(path).read_text(encoding="utf-8")


def build_user_prompt(title: str, synopsis: str, config: dict) -> str:
    refs = "、".join(config["style"]["cross_references"])
    return f"""以下の落語演目を題材に、じゅげむスタイルのNote記事を書いてください。

【演目名】
{title}

【Wikipediaのあらすじ】
{synopsis}

【接続先（1〜2つ選ぶ）】
{refs}

では、高座の幕が上がります。"""


def generate_article(title: str, synopsis: str) -> dict:
    """
    落語演目から記事を生成する。

    Returns:
        title    : 記事タイトル
        body     : 記事本文（マークダウン）
        rakugo_title : 元の演目名
        tags     : タグリスト
    """
    config = load_config()
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    print(f"  Claude APIで「{title}」を生成中...")
    message = client.messages.create(
        model=config["article"]["model"],
        max_tokens=config["article"]["max_tokens"],
        system=load_system_prompt(),
        messages=[{"role": "user", "content": build_user_prompt(title, synopsis, config)}],
    )

    body = message.content[0].text

    # タイトル抽出（最初の # 行）
    article_title = title
    m = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if m:
        article_title = m.group(1).strip()

    # タグ抽出
    tags = list(set(re.findall(r"#(\S+)", body) + config["note"]["tags"]))

    print(f"  生成完了: {len(body)}字")
    return {"title": article_title, "body": body, "rakugo_title": title, "tags": tags}


def save_article(article: dict, output_dir: str = "output") -> str:
    Path(output_dir).mkdir(exist_ok=True)
    safe = re.sub(r'[\\/*?:"<>|]', "", article["rakugo_title"])
    path = Path(output_dir) / f"{safe}.md"
    path.write_text(article["body"], encoding="utf-8")
    print(f"  記事を保存: {path}")
    return str(path)
