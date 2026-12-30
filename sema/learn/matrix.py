"""Engine 1: the Lexical Distance Matrix.

How much of a target language a learner already "owns" through a language they
know. Every figure carries its source, because published numbers differ a lot
by method (whole vocabularies, basic word lists, or a learner's word list).
"""
from __future__ import annotations

from dataclasses import dataclass

LANGUAGES = {"es": "Spanish", "en": "English", "fr": "French", "it": "Italian", "pt": "Portuguese", "de": "German"}

ETHNOLOGUE = "Ethnologue lexical similarity, as tabled in Wikipedia's 'Lexical similarity' article"
LUBLINER = ("Lubliner & Hiebert (2011), 'An analysis of English-Spanish cognates as a source of general "
            "academic language', Bilingual Research Journal 34:76-93")


@dataclass(frozen=True)
class Measure:
    value: float          # 0..1
    scope: str            # what the share is a share of
    source: str
    words: int | None = None  # how many concrete words that is, when the source counts them


MATRIX: dict[frozenset, list[Measure]] = {
    frozenset({"es", "en"}): [
        Measure(0.34, "of everyday English words (the General Service List) have a Spanish cognate", LUBLINER, 772),
        Measure(0.75, "of academic English words (the Academic Word List) have a Spanish cognate", LUBLINER, 426),
    ],
    frozenset({"es", "pt"}): [Measure(0.89, "lexical similarity", ETHNOLOGUE)],
    frozenset({"es", "it"}): [Measure(0.82, "lexical similarity", ETHNOLOGUE)],
    frozenset({"es", "fr"}): [Measure(0.75, "lexical similarity", ETHNOLOGUE)],
    frozenset({"en", "de"}): [Measure(0.60, "lexical similarity", ETHNOLOGUE)],
    frozenset({"en", "fr"}): [Measure(0.27, "lexical similarity", ETHNOLOGUE)],
    frozenset({"en", "pt"}): [Measure(0.20, "lexical similarity", ETHNOLOGUE)],
}

# Pairs the learning mode can actually teach (it has rules and word data for them).
SUPPORTED = {frozenset({"es", "en"})}


def measures(a: str, b: str) -> list[Measure]:
    return MATRIX.get(frozenset({a, b}), [])


def baseline(known: list[str], target: str) -> dict:
    """Pick the known language closest to the target and describe the head start."""
    best, best_ms = None, []
    for lang in known:
        if lang == target:
            continue
        ms = measures(lang, target)
        if ms and (not best_ms or ms[0].value > best_ms[0].value):
            best, best_ms = lang, ms
    if not best:
        return {"bridge": None, "target": target, "summary": "No similarity data for this pair yet.", "measures": []}
    words = sum(m.words or 0 for m in best_ms)
    head = f"{LANGUAGES[best]} → {LANGUAGES[target]}: " + "; ".join(f"{m.value:.0%} {m.scope}" for m in best_ms)
    if words:
        head += f". That is about {words:,} useful words you can already recognize."
    return {"bridge": best, "target": target, "summary": head, "supported": frozenset({best, target}) in SUPPORTED,
            "measures": [m.__dict__ for m in best_ms]}
