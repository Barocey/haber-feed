from digest import apply, drop_expired

batch = [{"link": x} for x in "abcd"]
cards = [{"id": 7, "title": "old", "summary": "", "region": "kibris", "topic": "Spor", "importance": 2, "links": ["z"]}]
base = {"title": "T", "summary": " s ", "region": "dunya", "topic": "Ekonomi", "importance": 9}
apply([
    {**base, "stories": [1, 2], "card": 0},
    {**base, "stories": [2, 3], "card": 7},  # 2 is already used
    {**base, "stories": [99], "card": 0},  # no such story
    {**base, "stories": [4], "card": 55},  # no such card, so it becomes a new one
], batch, cards)
assert [(c["id"], c["links"], c["importance"]) for c in cards] == [(7, ["z", "c"], 5), (8, ["a", "b"], 5), (9, ["d"], 5)]
assert (cards[0]["title"], cards[0]["summary"]) == ("T", "s")
apply([{**base, "stories": [1], "card": 7, "summary": ""}], [{"link": "e"}], cards)
assert cards[0]["summary"] == "s"  # an empty update keeps the old summary
assert [c["id"] for c in drop_expired(cards, {"c", "a"})] == [7, 8]
print("ok")
