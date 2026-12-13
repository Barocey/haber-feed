from datetime import datetime, timedelta, timezone

import digest
from notify import broken_note, message

NOW = datetime(2026, 12, 13, 3, 20, tzinfo=timezone.utc)  # 06:20 in Istanbul


def story(link, hours_ago=1, region="kibris"):
    return {"link": link, "title": f"t{link}", "summary": "", "source": f"s{link}", "region": region,
            "date": (NOW - timedelta(hours=hours_ago)).isoformat(timespec="seconds")}


def urls(card):
    return [link["url"] for link in card["links"]]


base = {"title": "T", "summary": " s ", "region": "dunya", "topic": "Ekonomi", "importance": 9}
cards = [digest.plain_card(story("z"))]
digest.apply([
    {**base, "stories": [1, 2], "card": 0},
    {**base, "stories": [2, 3], "card": 1},  # 2 is already used
    {**base, "stories": [99], "card": 0},  # no such story
    {**base, "stories": [4], "card": 2},  # card 2 was not on the list Gemini saw
], [story(x) for x in "abcd"], cards)
assert [urls(c) for c in cards] == [["z", "c"], ["a", "b"], ["d"]]
assert (cards[0]["title"], cards[0]["importance"], cards[1]["summary"]) == ("tz", 5, "s")

assert digest.due(NOW, {}) and not digest.due(NOW, {"2026-12-13": {}})
assert not digest.due(NOW - timedelta(hours=1), {})  # 05:20 is too early

# Gemini handles the first batch and then fails: nothing is lost, nothing from yesterday repeats.
digest.BATCH = 2
answers = [[{**base, "stories": [1, 2], "card": 0}]]
digest.ask = lambda prompt: answers.pop() if answers else (_ for _ in ()).throw(RuntimeError("limit"))
yesterday = {"to": (NOW - timedelta(days=1)).isoformat(timespec="seconds"), "cards": [digest.plain_card(story("old"))]}
status = {}
made = digest.make_digest(NOW, [story("a"), story("old"), story("b"), story("c"), story("x", 40)],
                          {"2026-12-12": yesterday}, status)
assert [urls(c) for c in made["cards"]] == [["a", "b"], ["c"]]
assert status["Gemini"]["error"] == "RuntimeError: limit"

text = message(made, NOW)
assert text.startswith("Günaydın! 13 Aralık Pazar") and "• T" in text and "Kıbrıs (1)\n• tc" in text
assert broken_note({"AA": {"last_ok": None, "error": "x"}, "BRT": {"last_ok": NOW.isoformat(), "error": "x"}}, NOW).endswith("kaynak: AA")
assert broken_note({"BRT": {"last_ok": NOW.isoformat(), "error": None}}, NOW) == ""
print("ok")
