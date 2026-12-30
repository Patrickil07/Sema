"""Learn while you listen: which words get underlined while Sema reads."""
from sema.config import Config
from sema.learn.listen import marks, segment_marks
from sema.server import make_app

LEARNING_ES = {"known": ["en"], "target": "es"}
LEARNING_EN = {"known": ["es"], "target": "en"}
ES = "La educación es la herramienta más importante para transformar la sociedad. La librería está en el centro."


def test_spanish_text_marks_bridges_by_family_with_offsets():
    r = marks(ES, LEARNING_ES)
    assert r["active"] and r["lang"] == "es"
    by_word = {m["word"]: m for m in r["marks"]}
    assert by_word["educación"]["family"] == "nouns" and by_word["educación"]["other"] == "education"
    assert by_word["importante"]["family"] == "adjectives"
    assert by_word["transformar"]["family"] == "verbs"
    assert "-ción → -tion" in by_word["educación"]["hint"]
    for m in r["marks"]:
        assert ES[m["start"]:m["end"]] == m["word"]
    assert "la" not in by_word and "es" not in by_word  # function words are never underlined


def test_false_friends_are_marked_as_warnings():
    m = {m["word"]: m for m in marks(ES, LEARNING_ES)["marks"]}["librería"]
    assert m["kind"] == "false_friend" and m["family"] == "false" and "bookshop" in m["hint"]


def test_only_the_language_being_learned_is_underlined():
    assert marks(ES, LEARNING_EN) == {"lang": "es", "active": False, "marks": []}
    en = marks("The nation is important for the university.", LEARNING_EN)
    assert en["active"] and {m["word"] for m in en["marks"]} >= {"nation", "important", "university"}


def test_language_is_decided_on_the_whole_reading():
    segs = [{"id": "s0", "text": ES}, {"id": "s1", "text": "OK, thank you."}]
    r = segment_marks(segs, LEARNING_ES)
    assert r["active"] and r["lang"] == "es" and set(r["segments"]) == {"s0", "s1"}
    assert 0.3 < r["coverage"] <= 1


async def test_marks_endpoint_follows_profile_and_switch(aiohttp_client, tmp_path):
    cfg = Config(tmp_path / "c.json")
    cfg.set("learning", LEARNING_ES)

    class Eng:
        config = cfg

    client = await aiohttp_client(make_app(Eng()))
    h = {"X-Sema-Token": cfg["server"]["token"]}
    assert (await client.post("/learn/marks", json={"segments": [{"id": "a", "text": ES}]})).status == 401
    r = await (await client.post("/learn/marks", json={"segments": [{"id": "a", "text": ES}]}, headers=h)).json()
    assert r["active"] and any(m["word"] == "sociedad" for m in r["segments"]["a"])
    cfg.set("learn_while_listening", False)
    r = await (await client.post("/learn/marks", json={"segments": [{"id": "a", "text": ES}]}, headers=h)).json()
    assert r == {"active": False, "segments": {}}
