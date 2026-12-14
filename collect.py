"""Reads every feed in sources.json and keeps the last 7 days in data/news.json."""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).parent
NEWS = ROOT / "data/news.json"
STATUS = ROOT / "data/status.json"
KEEP = timedelta(days=7)
MAX_BYTES = 10_000_000


def clean(text):
    """Feed text can be HTML inside escaped XML; return plain text."""
    text = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
    return " ".join(html.unescape(text).split())


def clean_link(link):
    """Drop tracking parameters so the same story always has the same link."""
    parts = urlsplit((link or "").strip())
    if parts.scheme not in ("http", "https"):
        return None
    query = [(k, v) for k, v in parse_qsl(parts.query) if not k.startswith(("utm_", "at_", "maca"))]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def parse_date(text):
    text = (text or "").strip()
    for parse in (parsedate_to_datetime, datetime.fromisoformat):
        try:
            date = parse(text)
        except ValueError:
            continue
        return date if date.tzinfo else date.replace(tzinfo=timezone.utc)
    return None


def parse_feed(raw, source, now):
    """RSS, RDF and Atom name things differently, so match on the tag without its namespace."""
    items = []
    # Cloudflare appends a <script> after the closing tag of some feeds, which is invalid XML.
    raw = re.sub(rb"(</(?:rss|feed|rdf:RDF)>).*", rb"\1", raw.strip(), flags=re.DOTALL)
    for node in ET.fromstring(raw).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"):
            continue
        field = {}
        for child in node:
            name = child.tag.split("}")[-1]
            value = "".join(child.itertext()).strip()
            if name == "link" and not value and child.get("rel", "alternate") == "alternate":
                value = child.get("href", "")
            if value:
                field.setdefault(name, value)
        title = clean(field.get("title"))
        link = clean_link(field.get("link"))
        date = next(filter(None, (parse_date(field.get(k)) for k in ("pubDate", "published", "date", "updated"))), None)
        if title and link and date:
            items.append({
                "link": link,
                "title": title,
                "summary": clean(field.get("description") or field.get("summary"))[:500],
                "source": source["name"],
                "region": source["region"],
                # Some sites stamp stories a little in the future.
                "date": min(date, now).astimezone(timezone.utc).isoformat(timespec="seconds"),
            })
    return items


def fetch(source, now):
    request = urllib.request.Request(source["url"], headers={"User-Agent": "Kincik/1.0 (personal RSS reader)"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            items = parse_feed(response.read(MAX_BYTES), source, now)
        return items, None if items else "no dated stories in feed"
    except Exception as error:  # one broken site must not stop the others
        return [], f"{type(error).__name__}: {error}"


def merge(old, new, now):
    """Keep the first copy of each link, drop anything older than 7 days, newest first."""
    stories = {}
    for item in [*old, *new]:
        stories.setdefault(item["link"], item)
    oldest = (now - KEEP).isoformat(timespec="seconds")
    return sorted((s for s in stories.values() if s["date"] >= oldest), key=lambda s: s["date"], reverse=True)


def wanted(item, sources):
    """A source can list site sections to skip, such as horoscopes. The section is the first part of the link's path."""
    section = urlsplit(item["link"]).path.strip("/").split("/")[0]
    return not any(s["name"] == item["source"] and section in s.get("skip", []) for s in sources)


def load(path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def save(path, data):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=0), "utf-8")


def main():
    now = datetime.now(timezone.utc)
    sources = json.loads((ROOT / "sources.json").read_text("utf-8"))
    old, status = load(NEWS, []), load(STATUS, {})
    known = {item["link"] for item in old}
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda s: fetch(s, now), sources))
    for source, (items, error) in zip(sources, results):
        entry = status.setdefault(source["name"], {"last_ok": None})
        entry["error"] = error
        if not error:
            entry["last_ok"] = now.isoformat(timespec="seconds")
    stories = merge(old, [item for items, _ in results for item in items], now)
    stories = [s for s in stories if wanted(s, sources)]
    for source, (items, error) in zip(sources, results):
        fresh = sum(s["source"] == source["name"] and s["link"] not in known for s in stories)
        print(f"{source['name']:16} {error or f'{len(items)} stories, {fresh} new'}")
    save(NEWS, stories)
    save(STATUS, status)
    print(f"Total: {len(stories)} stories in the last 7 days")
    if all(error for _, error in results):
        sys.exit("Every source failed")


if __name__ == "__main__":
    main()
