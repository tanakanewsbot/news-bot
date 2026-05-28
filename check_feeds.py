"""
RSSフィード疎通確認スクリプト
メール送信なしで各フィードのHTTPステータスと取得件数を表示する。
GitHub Actionsのログで動作確認に使う。
"""
import feedparser
import sys

UA = "Mozilla/5.0 (compatible; NewsBot/1.0)"

FEEDS_TO_TEST = [
    # 金融・経済
    ("Bloomberg Markets",   "https://feeds.bloomberg.com/markets/news.rss"),
    ("Bloomberg Economics", "https://feeds.bloomberg.com/economics/news.rss"),
    ("東洋経済",             "https://toyokeizai.net/list/feed/rss"),
    ("NHK経済",             "https://www.nhk.or.jp/rss/news/cat5.xml"),
    # 国内政治
    ("NHK政治",             "https://www.nhk.or.jp/rss/news/cat4.xml"),
    ("NHK社会",             "https://www.nhk.or.jp/rss/news/cat1.xml"),
    ("時事通信",             "https://www.jiji.com/rss/ranking.rdf"),
    # テクノロジー
    ("ITmedia",             "https://rss.itmedia.co.jp/rss/2.0/news_all.xml"),
    ("Publickey",           "https://www.publickey1.jp/atom.xml"),
    ("INTERNET Watch",      "https://internet.watch.impress.co.jp/data/rss/1.0/iw/feed.rdf"),
    # 海外
    ("BBC",                 "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Guardian",            "https://www.theguardian.com/world/rss"),
    ("TechCrunch",          "https://techcrunch.com/feed/"),
]

print("\n" + "=" * 75)
print(f"  {'媒体名':<22} {'HTTP':>5}  {'件数':>5}  サンプルタイトル")
print("=" * 75)

failed = []
for name, url in FEEDS_TO_TEST:
    try:
        f = feedparser.parse(url, agent=UA)
        status = getattr(f, "status", "N/A")
        n = len(f.entries)
        sample = f.entries[0].title[:40] if n > 0 else "（0件）"
        mark = "OK" if n > 0 else "NG"
        bozo_note = f"  [bozo: {f.bozo_exception}]" if f.bozo and n == 0 else ""
        print(f"  [{mark}] {name:<20} {str(status):>5}  {n:>4}件  {sample}{bozo_note}")
        if n == 0:
            failed.append(name)
    except Exception as e:
        print(f"  [NG] {name:<20}   ERR  ---件  例外: {e}")
        failed.append(name)

print("=" * 75)
if failed:
    print(f"\n[要対応] 0件のフィード: {', '.join(failed)}")
else:
    print("\n[OK] 全フィード正常")
print()
