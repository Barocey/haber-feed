from datetime import datetime, timedelta, timezone

from collect import clean, clean_link, merge, page_text, parse_feed, wanted

NOW = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
SOURCE = {"name": "Test", "region": "kibris"}

rss = b"""<rss><channel><title>Site</title>
<item><title><![CDATA[A &amp; B]]></title><link>https://x.com/1?utm_source=rss&amp;id=5#top</link>
<description>&lt;p&gt;Merhaba&lt;/p&gt;</description><pubDate>Sun, 13 Dec 2026 13:00:00 +0200</pubDate></item>
<item><title>Future</title><link>https://x.com/2</link><pubDate>Sun, 13 Dec 2026 23:00:00 +0000</pubDate></item>
<item><title>No date</title><link>https://x.com/3</link></item>
<item><title>Bad link</title><link>javascript:alert(1)</link><pubDate>Sun, 13 Dec 2026 10:00:00 +0000</pubDate></item>
</channel></rss> <script>x && y</script>"""
first, future = parse_feed(rss, SOURCE, NOW)
assert (first["title"], first["link"], first["summary"]) == ("A & B", "https://x.com/1?id=5", "Merhaba")
assert first["date"] == "2026-12-13T11:00:00+00:00"
assert future["date"] == NOW.isoformat()

atom = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>T</title>
<link rel="alternate" href="https://x.com/4"/><published>2026-12-13T13:05:00+03:00</published></entry></feed>"""
assert parse_feed(atom, SOURCE, NOW)[0]["date"] == "2026-12-13T10:05:00+00:00"

old = {"link": "a", "title": "first", "date": (NOW - timedelta(days=1)).isoformat()}
again = {**old, "title": "second"}
expired = {"link": "b", "title": "old", "date": (NOW - timedelta(days=8)).isoformat()}
assert merge([old, expired], [again], NOW) == [old]
assert clean("<b>a</b>\n b") == "a b" and clean_link("") is None

sources = [{"name": "A", "skip": ["astroloji"]}, {"name": "B"}]
assert not wanted({"link": "https://x.com/astroloji/koc-1", "source": "A"}, sources)
assert wanted({"link": "https://x.com/spor/astroloji-2", "source": "A"}, sources)
assert wanted({"link": "https://x.com/astroloji/3", "source": "B"}, sources) and wanted({"link": "https://x.com", "source": "A"}, sources)
sources = [{"name": "A", "skip_title": r" \d\d\.\d\d\.\d{4}$"}]
assert not wanted({"link": "https://x.com/1", "source": "A", "title": "Ana Haber 13.12.2026"}, sources)
assert wanted({"link": "https://x.com/1", "source": "A", "title": "13.12.2026 kazası"}, sources)
assert page_text("<h5>date</h5><!-- <p>ad</p> --><script>x()</script><h6></h6><p>Bir &amp; iki</p>", "</h5>") == "Bir & iki"
assert page_text("<p>a changed page</p>", "</h5>") == ""
print("ok")
