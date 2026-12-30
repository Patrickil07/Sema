"""Learn while you listen: the words to underline while Sema reads a text aloud.

When the text is in the language the learner is learning, every word they can
already recognize through their own language (a bridge) is marked with its rule
family, so the reader can underline it in that family's color. False friends
are marked too, so they can be shown as a warning.
"""
from __future__ import annotations

from . import rules as R
from .bridge import analyze, detect_language
from .lessons import FAMILY_OF

# The same colors as the learning page (one per rule family, as in Selah).
FAMILY_COLORS = {
    "nouns": "#1f4fa8", "adjectives": "#8a5aa8", "verbs": "#b4522f", "adverbs": "#d0874a",
    "endings": "#3a7d6b", "beginnings": "#6d8a2c", "spelling": "#2f7fb4", "same": "#5b6fb8",
    "lookalikes": "#a8771a", "false": "#b3261e",
}


def family_of(token) -> str:
    """The rule family a bridge belongs to, for its underline color."""
    if token.kind == "false_friend":
        return "false"
    if token.kind == "identical":
        return "same"
    for r in token.rules:
        if r in ("accents", "irregular"):
            continue
        return FAMILY_OF.get(R.LESSON_OF.get(r, r), "endings")
    return "lookalikes" if "irregular" in token.rules else "same"


def _hint(token) -> str:
    """One short line for a tooltip: "nación = nation · -ción → -tion"."""
    if token.kind == "false_friend":
        return token.note
    titles = [R.ALL_RULES[r].title for r in token.rules if r in R.ALL_RULES and r != "accents"]
    if token.kind == "identical":
        titles = titles or ["same word"]
    if "irregular" in token.rules:
        titles = ["look-alike to memorize"]
    return f"{token.word} = {token.other}" + (f" · {', '.join(titles)}" if titles else "")


def listening_lang(profile: dict | None) -> str:
    """The language whose words get underlined: the one the learner is learning."""
    profile = profile or {}
    target = profile.get("target") or "en"
    return target if target in ("es", "en") else "en"


def marks(text: str, profile: dict | None = None, lang: str | None = None) -> dict:
    """Bridges and false friends in one text, with character offsets into it.

    Returns {"lang", "active", "marks": [...]}; "active" is False (and there are
    no marks) when the text is not in the language being learned."""
    lang = lang or detect_language(text)
    if lang != listening_lang(profile):
        return {"lang": lang, "active": False, "marks": []}
    result = analyze(text, lang=lang)
    out = []
    for t in result["tokens"]:
        if not (t.is_bridge or t.kind == "false_friend"):
            continue
        fam = family_of(t)
        out.append({"start": t.start, "end": t.end, "word": t.word, "other": t.other, "kind": t.kind,
                    "family": fam, "color": FAMILY_COLORS[fam], "hint": _hint(t)})
    return {"lang": lang, "active": True, "marks": out,
            "coverage": result["coverage"], "bridged": result["bridged"],
            "content_words": result["content_words"]}


def segment_marks(segments: list[dict], profile: dict | None = None) -> dict:
    """Marks for each sentence of a reading. The language is decided once, on the
    whole text, so one short English quote inside a Spanish article doesn't flip it."""
    whole = " ".join(str(s.get("text", "")) for s in segments)
    lang = detect_language(whole) if whole.strip() else "en"
    active = lang == listening_lang(profile)
    out, bridged, content = {}, 0, 0
    if active:
        for s in segments:
            m = marks(str(s.get("text", "")), profile, lang=lang)
            out[str(s.get("id"))] = m["marks"]
            bridged += m["bridged"]
            content += m["content_words"]
    return {"lang": lang, "active": active, "segments": out,
            "coverage": bridged / content if content else 0.0}
