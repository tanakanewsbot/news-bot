import feedparser
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import os
import time

try:
    from deep_translator import GoogleTranslator
    TRANSLATOR_AVAILABLE = True
except ImportError:
    TRANSLATOR_AVAILABLE = False

# 一部サイトがデフォルトのfeedparserをブロックするためブラウザ風UAを使用
FEEDPARSER_UA = "Mozilla/5.0 (compatible; NewsBot/1.0)"

# 各媒体から取得する件数
ITEMS_PER_SOURCE = 2

FEEDS = {
    "💰 金融・経済": [
        # Bloomberg: 英語RSS（記事が取れれば和訳）
        {"url": "https://feeds.bloomberg.com/markets/news.rss",    "name": "Bloomberg",   "lang": "en"},
        {"url": "https://feeds.bloomberg.com/economics/news.rss",  "name": "Bloomberg",   "lang": "en"},
        # 国内経済メディア（Bloomberg が0件の場合も含めて補完）
        {"url": "https://toyokeizai.net/list/feed/rss",            "name": "東洋経済",    "lang": "ja"},
        {"url": "https://www.nhk.or.jp/rss/news/cat5.xml",         "name": "NHK",         "lang": "ja"},
    ],
    "🏛️ 国内政治・政策": [
        {"url": "https://www.nhk.or.jp/rss/news/cat4.xml",  "name": "NHK政治",  "lang": "ja"},
        {"url": "https://www.nhk.or.jp/rss/news/cat1.xml",  "name": "NHK社会",  "lang": "ja"},
        {"url": "https://www.jiji.com/rss/ranking.rdf",     "name": "時事通信", "lang": "ja"},
    ],
    "💻 テクノロジー（AI・DX・サイバー）": [
        {"url": "https://rss.itmedia.co.jp/rss/2.0/news_all.xml",                 "name": "ITmedia",       "lang": "ja"},
        {"url": "https://www.publickey1.jp/atom.xml",                              "name": "Publickey",     "lang": "ja"},
        # ZDNet Japan は2023年終了 → INTERNET Watch で代替
        {"url": "https://internet.watch.impress.co.jp/data/rss/1.0/iw/feed.rdf", "name": "INTERNET Watch","lang": "ja"},
    ],
    "🌐 海外ニュース": [
        {"url": "https://feeds.bbci.co.uk/news/world/rss.xml",  "name": "BBC",        "lang": "en"},
        # Reuters の旧URL(feeds.reuters.com)は廃止済み → The Guardian で代替
        {"url": "https://www.theguardian.com/world/rss",        "name": "Guardian",   "lang": "en"},
        {"url": "https://techcrunch.com/feed/",                 "name": "TechCrunch", "lang": "en"},
    ],
}


def translate_title(title):
    """英語タイトルを日本語に翻訳する。失敗時は原文を返す。"""
    if not TRANSLATOR_AVAILABLE:
        return title
    try:
        translator = GoogleTranslator(source="auto", target="ja")
        translated = translator.translate(title)
        time.sleep(0.3)  # 連続リクエスト制限を避ける
        return translated if translated else title
    except Exception as e:
        print(f"  翻訳エラー: {e}")
        return title


def fetch_news():
    """各媒体から ITEMS_PER_SOURCE 件ずつ取得しバランスよく混在させる。"""
    news = {}
    for category, sources in FEEDS.items():
        print(f"\n=== {category} ===")
        items = []
        for source in sources:
            url = source["url"]
            source_name = source["name"]
            is_english = source.get("lang", "ja") == "en"
            try:
                feed = feedparser.parse(url, agent=FEEDPARSER_UA)
                http_status = getattr(feed, "status", "N/A")
                n_entries = len(feed.entries)

                if n_entries == 0:
                    bozo_msg = ""
                    if feed.bozo:
                        bozo_msg = f" | bozo: {getattr(feed, 'bozo_exception', '')}"
                    print(f"  [{source_name}] 0件  HTTP={http_status}{bozo_msg}")
                    continue

                count = 0
                for entry in feed.entries:
                    if count >= ITEMS_PER_SOURCE:
                        break
                    title = entry.get("title", "タイトルなし")
                    if is_english:
                        title = translate_title(title)
                    items.append({
                        "title": title,
                        "link": entry.get("link", ""),
                        "source": source_name,
                    })
                    count += 1
                print(f"  [{source_name}] {count}件取得  HTTP={http_status}")
            except Exception as e:
                print(f"  [{source_name}] 例外エラー: {e}")
        print(f"  合計: {len(items)}件")
        news[category] = items
    return news


def create_email_body(news):
    today = datetime.now().strftime("%Y年%m月%d日")
    body = (
        '<html>\n'
        '<body style="font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">\n'
        f'  <h2 style="border-left: 4px solid #1a73e8; padding-left: 10px;">📰 今日のニュース　{today}</h2>\n'
    )
    for category, items in news.items():
        body += (
            f'  <h3 style="color: #444; border-bottom: 2px solid #eee; padding-bottom: 6px;">'
            f'{category}</h3>\n'
            '  <ul style="padding-left: 20px;">\n'
        )
        if items:
            for item in items:
                # スパン背景色はメーラーによって消えるためテキスト形式（媒体名）を採用
                source_label = (
                    f'<span style="color:#888; font-size:12px; margin-left:8px;">'
                    f'（{item["source"]}）</span>'
                )
                body += (
                    f'    <li style="margin-bottom: 10px;">'
                    f'<a href="{item["link"]}" style="color: #1a73e8; text-decoration: none;">'
                    f'{item["title"]}</a>{source_label}</li>\n'
                )
        else:
            body += '    <li style="color: #999;">記事を取得できませんでした</li>\n'
        body += '  </ul>\n'

    body += (
        '  <hr style="border: none; border-top: 1px solid #eee; margin-top: 30px;">\n'
        '  <p style="color: #aaa; font-size: 12px;">このメールはニュースボットが自動送信しています。</p>\n'
        '</body>\n'
        '</html>\n'
    )
    return body


def send_email(body):
    gmail_user = os.environ["GMAIL_USER"]
    gmail_password = os.environ["GMAIL_APP_PASSWORD"]
    today = datetime.now().strftime("%m月%d日")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"📰 今日のニュース {today}"
    msg["From"] = gmail_user
    msg["To"] = gmail_user

    msg.attach(MIMEText(body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, gmail_user, msg.as_string())

    print("\nメール送信完了！")


if __name__ == "__main__":
    print("ニュースを取得中...")
    news = fetch_news()
    print("\nメールを作成中...")
    body = create_email_body(news)
    print("メールを送信中...")
    send_email(body)
