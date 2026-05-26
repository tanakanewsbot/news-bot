import feedparser
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import os

FEEDS = {
    "💰 金融・経済": [
        "https://www.nhk.or.jp/rss/news/cat5.xml",
        "https://toyokeizai.net/list/feed/rss",
    ],
    "🏛️ 国内政治・政策": [
        "https://www.nhk.or.jp/rss/news/cat4.xml",
        "https://www.nhk.or.jp/rss/news/cat1.xml",
    ],
    "💻 テクノロジー（AI・DX・サイバー）": [
        "https://rss.itmedia.co.jp/rss/2.0/news_all.xml",
        "https://japan.zdnet.com/rss/news/",
    ],
}

ITEMS_PER_CATEGORY = 5


def fetch_news():
    news = {}
    for category, urls in FEEDS.items():
        items = []
        for url in urls:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries:
                    if len(items) >= ITEMS_PER_CATEGORY:
                        break
                    items.append({
                        "title": entry.get("title", "タイトルなし"),
                        "link": entry.get("link", ""),
                    })
            except Exception as e:
                print(f"取得エラー: {url} - {e}")
            if len(items) >= ITEMS_PER_CATEGORY:
                break
        news[category] = items[:ITEMS_PER_CATEGORY]
    return news


def create_email_body(news):
    today = datetime.now().strftime("%Y年%m月%d日")
    body = f"""
<html>
<body style="font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">
  <h2 style="border-left: 4px solid #1a73e8; padding-left: 10px;">📰 今日のニュース　{today}</h2>
"""
    for category, items in news.items():
        body += f'  <h3 style="color: #444; border-bottom: 2px solid #eee; padding-bottom: 6px;">{category}</h3>\n  <ul style="padding-left: 20px;">\n'
        if items:
            for item in items:
                body += f'    <li style="margin-bottom: 10px;"><a href="{item["link"]}" style="color: #1a73e8; text-decoration: none;">{item["title"]}</a></li>\n'
        else:
            body += '    <li style="color: #999;">記事を取得できませんでした</li>\n'
        body += "  </ul>\n"

    body += """
  <hr style="border: none; border-top: 1px solid #eee; margin-top: 30px;">
  <p style="color: #aaa; font-size: 12px;">このメールはニュースボットが自動送信しています。</p>
</body>
</html>
"""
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

    print("メール送信完了！")


if __name__ == "__main__":
    print("ニュースを取得中...")
    news = fetch_news()
    print("メールを作成中...")
    body = create_email_body(news)
    print("メールを送信中...")
    send_email(body)
