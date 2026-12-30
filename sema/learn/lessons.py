"""Lessons and practice: one lesson per rule of divergence, most useful rule first."""
from __future__ import annotations

import random

from . import rules as R
from .bridge import _explain, _pairs
from .data_es_en import COGNATES, FALSE_FRIENDS


# Rule families, shown as colored groups on the map (like book groups in Selah).
FAMILIES = [
    ("nouns", "Nouns", "cion-tion sion-sion dad-ty tad-ty encia-ence ancia-ance cia-cy cio-ce ia-y io-y ismo-ism ista-ist ura-ure ulo-le"),
    ("adjectives", "Adjectives", "oso-ous ario-ary ante-ant ente-ent iante-ent ico-ic ico-ical ivo-ive cional-tional io-ious"),
    ("verbs", "Verbs", "izar-ize ificar-ify ar-ate ar-e ar- er- ir-e ir- ado-ated ado-ed ido-ed"),
    ("adverbs", "Adverbs", "mente-ly"),
    ("endings", "Any word", "o- o-e ro-er"),
    ("beginnings", "Beginnings", "es-s des-dis"),
    ("spelling", "Spelling", "f-ph t-th i-y c-ch cu-qu double nm-mm"),
    ("same", "Same word", "same"),
    ("lookalikes", "Look-alikes", "irregular"),
    ("false", "False friends", "false_friends"),
]
# Why the different words are different, by theme (the 65-70% side of the split).
THEMES = [
    ("grammar", "Grammar words", "the, of, and, with, but... The glue of every sentence. English kept its Old English "
     "grammar words and Spanish kept Latin ones, so they almost never match. There are few of them and they repeat "
     "constantly, so learn them as a set first: they are a big share of any page."),
    ("actions", "Actions", "Everyday verbs (get, make, take, go, say) are Germanic in English. Their Spanish "
     "partners (conseguir, hacer, tomar, ir, decir) come from Latin. Formal verbs are the opposite: "
     "they usually are twins (continue, decide, create)."),
    ("describing", "Describing words", "Short, common adjectives (good, big, old, new) are Germanic and differ. "
     "Longer, more formal ones (important, different, possible) are usually twins."),
    ("people", "People", "Family and everyday people words (mother, son, friend, child) are inherited Germanic words."),
    ("time", "Time and numbers", "Numbers, days and units of time are among the oldest words in each language, "
     "so they differ. Most month names are the exception: they are twins."),
    ("things", "Things and places", "Concrete everyday nouns (house, water, road, money) are Germanic in English. "
     "Abstract and technical nouns usually are twins."),
]
FAMILY_OF = {rid: fid for fid, _, ids in FAMILIES for rid in ids.split()}


def _lesson_rules(used: tuple) -> list[str]:
    """A pair belongs to every lesson whose rule it uses (filosofía is in -ía → -y and f → ph)."""
    out = []
    for r in used:
        if r not in ("accents", "irregular"):
            r = R.LESSON_OF.get(r, r)
            if r not in out:
                out.append(r)
    return out


def lessons() -> list[dict]:
    """Every rule with the curated word pairs it explains, biggest payoff first."""
    groups: dict[str, list] = {}
    for es, en in _pairs(COGNATES):
        keys = _lesson_rules(_explain(es, en)) or ["same" if R.plain(es) == R.plain(en) else "irregular"]
        for key in keys:
            groups.setdefault(key, []).append((es, en))
    out = []
    for key, pairs in groups.items():
        if key == "same":
            title, tip = "Same word", "Written the same in both languages (maybe without the accent): hotel, animal, decisión → decision."
        elif key == "irregular":
            title, tip = "Look-alikes to memorize", "Clearly related, but no simple rule: ciudad → city, calidad → quality."
        else:
            rule = R.ALL_RULES[key]
            title, tip = rule.title, rule.tip
        out.append({"id": key, "title": title, "tip": tip, "pairs": pairs, "count": len(pairs)})
    # Word endings first (they unlock whole families of words), then spelling
    # rules, then the leftovers.
    def order(l):
        kind = R.ALL_RULES[l["id"]].kind if l["id"] in R.ALL_RULES else "rest"
        return ({"suffix": 0, "prefix": 0, "spelling": 1}.get(kind, 2), -l["count"])
    out.sort(key=order)
    for l in out:
        l["family"] = FAMILY_OF.get(l["id"], "endings")
    out.append({"id": "false_friends", "title": "False friends", "count": len(list(_pairs(FALSE_FRIENDS))),
                "tip": "These look like a bridge and are not. Learn them as exceptions.",
                "pairs": [(es, rest.split("|")[1].strip()) for es, rest in _pairs(FALSE_FRIENDS)],
                "looks": {es: rest.split("|")[0].strip() for es, rest in _pairs(FALSE_FRIENDS)}, "family": "false"})
    return out


def links() -> dict:
    """How often two rules work together on one word (filosofía uses -ía → -y and f → ph).
    Shown like Selah's "most connected books"."""
    out: dict[str, dict[str, int]] = {}
    for es, en in _pairs(COGNATES):
        rs = _lesson_rules(_explain(es, en))
        for a in rs:
            for b in rs:
                if a != b:
                    out.setdefault(a, {})[b] = out.setdefault(a, {}).get(b, 0) + 1
    return out


def practice(lesson_id: str, known: str = "es", n: int = 6, rng: random.Random | None = None) -> list[dict]:
    """Quiz items for one lesson. The prompt is in the language the learner knows,
    and they write the word in the language they are learning."""
    rng = rng or random.Random()
    lesson = next(l for l in lessons() if l["id"] == lesson_id)
    pairs = list(lesson["pairs"])
    rng.shuffle(pairs)
    items = []
    for es, en in pairs[:n]:
        if lesson_id == "false_friends":
            items.append({"prompt": es, "answer": en, "hint": "What does it really mean?"})
        elif known == "es":
            items.append({"prompt": es, "answer": en, "hint": lesson["title"]})
        else:
            items.append({"prompt": en, "answer": es, "hint": lesson["title"]})
    return items


def check(given: str, expected: str) -> bool:
    """Accept any of several meanings ("current, present-day") and ignore accents and case."""
    g = R.plain(given.strip())
    options = [R.plain(x.strip()) for x in expected.replace(" or ", ",").split(",")]
    options += [o.split("(")[0].strip() for o in options]
    options += [o[3:] for o in options if o.startswith("to ")]
    return bool(g) and g in options
