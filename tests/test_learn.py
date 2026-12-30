import random

import pytest

from sema.learn import analyze, baseline, lookup
from sema.learn.bridge import _explain, _pairs, lexicon
from sema.learn.data_es_en import COGNATES
from sema.learn.lessons import check, lessons, practice

ES = ("La educación es la herramienta más importante para transformar la sociedad. Los estudiantes "
      "de la universidad estudian historia, biología y filosofía con mucha curiosidad. Mi hermana está "
      "embarazada y actualmente trabaja en una librería.")


@pytest.fixture(params=[False, True], ids=["curated", "wordlists"])
def lex(request):
    return lexicon(request.param)


def test_baseline_is_sourced():
    b = baseline(["es"], "en")
    assert b["bridge"] == "es" and b["supported"]
    assert "34%" in b["summary"] and "1,198" in b["summary"]
    assert "Lubliner" in b["measures"][0]["source"]
    assert baseline(["es", "en"], "pt")["bridge"] == "es"  # closest known language wins


def test_rules_explain_most_curated_pairs():
    pairs = list(_pairs(COGNATES))
    explained = [p for p in pairs if _explain(*p) != ("irregular",)]
    assert len(explained) / len(pairs) > 0.85


@pytest.mark.parametrize("es,en,rule", [
    ("nación", "nation", "cion-tion"), ("universidad", "university", "dad-ty"),
    ("rápidamente", "rapidly", "amente-ly"), ("famoso", "famous", "oso-ous"),
    ("filosofía", "philosophy", "f-ph"), ("especial", "special", "es-s"),
    ("posible", "possible", "double"), ("organizar", "organize", "izar-ize"),
])
def test_rule_links(es, en, rule):
    assert rule in _explain(es, en)


def test_both_directions(lex):
    b = lookup("información", "es", lex)
    assert (b.kind, b.other) == ("cognate", "information") and "cion-tion" in b.rules
    b = lookup("information", "en", lex)
    assert (b.kind, b.other) == ("cognate", "información")
    assert lookup("hotel", "es", lex).kind == "identical"
    assert lookup("estudiantes", "es", lex).other == "student"


def test_false_friends(lex):
    b = lookup("embarazada", "es", lex)
    assert b.kind == "false_friend" and "pregnant" in b.note
    b = lookup("library", "en", lex)
    assert b.kind == "false_friend" and b.other == "librería"


def test_no_chance_lookalikes():
    lex = lexicon(True)
    for word, lang in (("países", "es"), ("many", "en"), ("hermana", "es"), ("people", "en")):
        assert not lookup(word, lang, lex).is_bridge, word


def test_wordlists_find_cognates_beyond_the_list():
    lex = lexicon(True)
    if not lex.has_wordlists:
        pytest.skip("wordfreq not installed")
    for word, other in (("inflación", "inflation"), ("vehículos", "vehicle"), ("tecnología", "technology")):
        b = lookup(word, "es", lex)
        assert b.is_bridge and b.other == other and b.source == "rules"


def test_analyze_scores_and_marks():
    r = analyze(ES, lex=lexicon(False))
    assert r["lang"] == "es"
    assert {"embarazada", "actualmente", "librería"} <= set(r["false_friends"])
    assert 0.4 < r["coverage"] < 0.9
    tok = next(t for t in r["tokens"] if t.word == "educación")
    assert ES[tok.start:tok.end] == "educación"
    assert dict(r["rules"]).get("cion-tion", 0) >= 1
    assert analyze("The president studied biology at the university.")["lang"] == "en"


def test_lessons_and_practice():
    ls = lessons()
    ids = [l["id"] for l in ls]
    assert "cion-tion" in ids[:5] and ids[-1] == "false_friends"
    items = practice("cion-tion", known="es", n=3, rng=random.Random(1))
    assert len(items) == 3 and all(i["answer"].endswith("tion") for i in items)
    items = practice("cion-tion", known="en", n=2, rng=random.Random(1))
    assert all(i["answer"].endswith("ción") for i in items)
    assert check("Nation", "nation") and check("nacion", "nación")
    assert check("attend", "to attend (a class, a meeting)") and check("current", "current, present-day")
    assert not check("", "nation") and not check("notion", "nation")


def test_everyday_split():
    from sema.learn.data_everyday import EVERYDAY
    from sema.learn.lessons import FAMILY_OF, THEMES
    assert len(EVERYDAY) == 1000 and len({e[0] for e in EVERYDAY}) == 1000
    kinds = [e[2] for e in EVERYDAY]
    share = kinds.count("twin") / 1000
    assert 0.25 < share < 0.40  # in line with the 34% research figure
    themes = {t for t, _, _ in THEMES}
    families = set(FAMILY_OF.values()) | {"same", "lookalikes"}
    for en, es, kind, group, _ in EVERYDAY:
        assert es, en
        assert group in (themes if kind == "diff" else families if kind == "twin" else {"false"}), (en, group)
