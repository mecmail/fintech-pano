import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    {"url": "https://fintechtime.com/feed/", "source": "Fintechtime", "region": "TR"},
    {"url": "https://webrazzi.com/etiket/fintech/feed/", "source": "Webrazzi", "region": "TR"},
    {"url": "https://fintech.global/feed/", "source": "FinTech Global", "region": "Global"},
    {"url": "https://ffnews.com/feed/", "source": "FF News", "region": "Global"},
]

def classify_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["yapay zeka", "yapay zekâ", "ai ", "agentic", "llm", "machine learning"]):
        return "AI ve Fintech"
    if any(k in t for k in ["ödeme", "payment", "pos", "cüzdan", "wallet", "kart", "fast", "troy"]):
        return "Ödeme Sistemleri"
    if any(k in t for k in ["iş ilanı", "kariyer", "hiring", "job", "product manager"]):
        return "İş İlanları"
    if any(k in t for k in ["eğitim", "sertifika", "akademi", "course", "executive education"]):
        return "Eğitimler"
    if any(k in t for k in ["röportaj", "zirve", "konferans", "podcast", "ceo"]):
        return "Röportaj & Özet"
    if any(k in t for k in ["rapor", "report", "insights", "araştırma", "sayısı çıktı"]):
        return "Sektör Kaynakları"
    if any(k in t for k in ["banka", "bank", "lisans", "onay", "yatırım", "funding"]):
        return "Firma & Banka"
    return "Fintech Teknolojileri"

def clean_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", txt).strip()[:260]

def parse_date(pub_date: str) -> str:
    try:
        dt = parsedate_to_datetime(pub_date)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

def fetch_rss(feed_cfg):
    items = []
    req = urllib.request.Request(feed_cfg["url"], headers={"User-Agent": "FinPulseBot/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    for idx, entry in enumerate(root.findall(".//item")[:8]):
        title = (entry.findtext("title") or "").strip()
        link = (entry.findtext("link") or "").strip()
        desc = clean_html(entry.findtext("description") or "")
        pub = parse_date(entry.findtext("pubDate") or "")
        if not title or not link:
            continue
        cat = classify_category(f"{title} {desc}")
        items.append({
            "id": f"rss-{feed_cfg['region'].lower()}-{abs(hash(link)) % 1000000}",
            "title": title,
            "category": cat,
            "region": feed_cfg["region"],
            "date": pub,
            "source": feed_cfg["source"],
            "url": link,
            "summary": desc or title,
            "highlights": [f"Kaynak: {feed_cfg['source']}", f"Kategori: {cat}"],
            "tags": [feed_cfg["region"], cat]
        })
    return items

def main():
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            existing = json.load(f)
            current_items = existing.get("items", [])
    except Exception:
        current_items = []

    seen_urls = {i.get("url") for i in current_items if i.get("url")}
    new_items = []
    for feed in FEEDS:
        try:
            for item in fetch_rss(feed):
                if item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    new_items.append(item)
        except Exception as e:
            print(f"Feed atlandi ({feed['url']}): {e}")

    merged = new_items + current_items
    merged.sort(key=lambda x: x.get("date", ""), reverse=True)
    merged = merged[:45]

    payload = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "items": merged
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Guncellendi: {len(new_items)} yeni kayit, toplam {len(merged)} kayit.")

if __name__ == "__main__":
    main()
