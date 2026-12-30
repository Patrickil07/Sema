"""Lessons and practice: one lesson per rule of divergence, most useful rule first."""
from __future__ import annotations

import random

from . import rules as R
from .bridge import _explain, _pairs
from .data_es_en import COGNATES, FALSE_FRIENDS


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
    out.append({"id": "false_friends", "title": "False friends", "count": len(list(_pairs(FALSE_FRIENDS))),
                "tip": "These look like a bridge and are not. Learn them as exceptions.",
                "pairs": [(es, rest.split("|")[1].strip()) for es, rest in _pairs(FALSE_FRIENDS)]})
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
