"""Find the bridges between a Spanish or English text and the learner's other language.

A bridge is a word the learner can already recognize: the same word, or a
cognate whose spelling follows one of the rules in rules.py. False friends are
flagged, because they look like bridges and are not.
"""
from __future__ import annotations

import functools
import re
from dataclasses import dataclass, field

from . import rules as R
from .data_es_en import COGNATES, FALSE_FRIENDS, NOT_COGNATES, STOPWORDS

WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)


@dataclass
class Bridge:
    word: str                 # as written in the text
    lang: str                 # language of the word: "es" or "en"
    kind: str                 # identical | cognate | false_friend | function | other
    other: str = ""           # the counterpart in the other language
    rules: tuple = ()         # rule ids that link the two spellings
    source: str = ""          # curated | rules | wordlist
    note: str = ""            # what a false friend really means
    start: int = 0
    end: int = 0

    @property
    def is_bridge(self) -> bool:
        return self.kind in ("identical", "cognate")

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d["rules"] = [{"id": r, "title": R.ALL_RULES[r].title if r in R.ALL_RULES else r} for r in self.rules]
        return d


def _pairs(block: str):
    for line in block.strip().splitlines():
        left, right = (x.strip() for x in line.split("=", 1))
        yield left, right


class Lexicon:
    """The curated Spanish-English data, plus big frequency word lists when the
    optional `wordfreq` package is installed (they let the rules find cognates
    that are not in the curated list)."""

    def __init__(self, use_wordlists: bool = True, size: int = 40000):
        self.es_en = {}           # plain spanish -> (spanish, english)
        self.en_es = {}           # plain english -> (english, spanish)
        for es, en in _pairs(COGNATES):
            self.es_en[R.plain(es)] = (es, en)
            self.en_es.setdefault(R.plain(en), (en, es))
        self.false_es = {}        # plain spanish -> (spanish, looks like, means)
        self.false_en = {}        # plain english look-alike -> same tuple
        for es, rest in _pairs(FALSE_FRIENDS):
            looks, means = (x.strip() for x in rest.split("|", 1))
            self.false_es[R.plain(es)] = (es, looks, means)
            self.false_en.setdefault(R.plain(looks), (es, looks, means))
        self.words = {"es": {}, "en": {}}   # lang -> skeleton -> [words], most frequent first
        self.rank = {"es": {}, "en": {}}
        self.has_wordlists = False
        if use_wordlists:
            try:
                from wordfreq import top_n_list
                for lang in ("es", "en"):
                    for i, w in enumerate(top_n_list(lang, size)):
                        if w.isalpha() and len(w) >= 4:
                            self._add(lang, w, i)
                self.has_wordlists = True
            except ImportError:
                pass
        for es, en in _pairs(COGNATES):
            self._add("es", es, 10**6)
            self._add("en", en, 10**6)

    def _add(self, lang, word, rank):
        p = R.plain(word)
        if p in self.rank[lang]:
            return
        self.rank[lang][p] = rank
        self.words[lang].setdefault(R.skeleton(word, lang), []).append(word)


@functools.lru_cache(maxsize=2)
def lexicon(use_wordlists: bool = True) -> Lexicon:
    return Lexicon(use_wordlists)


def _explain(es: str, en: str) -> tuple:
    """The rules that turn this Spanish word into this English one, or ("irregular",)."""
    target = R.skeleton(en, "en")
    best = None
    for cand, used in R.es_to_en_candidates(es):
        if R.skeleton(cand, "es") == target and (best is None or len(used) < len(best)):
            best = used
    if best is None:
        return ("irregular",)
    return best + R.spelling_rules(es, en)


WEAK = {"o-", "a-", "e-", "o-e", "a-e"}
STRONG_SPELLING = {"f-ph", "t-th", "i-y", "cu-qu"}


def _by_rules(word: str, lang: str, lex: Lexicon):
    """Look for a cognate in the other language by running the spelling rules.

    Frequency word lists hold loanwords and names (Spanish lists contain
    "people", English ones "herman"), so a match must change the spelling by a
    real rule, and matches found only through a final-vowel change must be
    common words."""
    other = "en" if lang == "es" else "es"
    gen = R.es_to_en_candidates if lang == "es" else R.en_to_es_candidates
    best = None
    for cand, used in gen(word):
        for hit in lex.words[other].get(R.skeleton(cand, lang), []):
            if hit in STOPWORDS[other] or len(hit) < 4:
                continue
            es, en = (word, hit) if lang == "es" else (hit, word)
            spelling = R.spelling_rules(es, en)
            same = R.plain(hit) == R.plain(word)
            if not same and not used and not STRONG_SPELLING.intersection(spelling):
                continue
            rank = lex.rank[other].get(R.plain(hit), 10**7)
            own = lex.rank[lang].get(R.plain(word), 30000)
            curated = R.plain(hit) in (lex.en_es if other == "en" else lex.es_en)
            if not curated:
                # Real cognates are used about as often in both languages; a big gap
                # means a loanword, a name, or a chance look-alike (many / manía).
                gap = (max(rank, own) + 500) / (min(rank, own) + 500)
                if rank > 20000 or gap > 8 or (same and gap > 3):
                    continue
                if set(used) <= WEAK and not same and (rank > 10000 or len(R.plain(word)) < 5):
                    continue
            if same:
                used, spelling = (), tuple(x for x in spelling if x == "accents")
            score = (len(used), rank)
            if best is None or score < best[0]:
                best = (score, hit, used + spelling)
    if not best:
        return None
    return best[1], best[2]


def lookup(word: str, lang: str, lex: Lexicon | None = None) -> Bridge:
    lex = lex or lexicon()
    p = R.plain(word)
    low = word.lower()
    if low in STOPWORDS[lang] or len(p) < 3:
        return Bridge(word, lang, "function")
    if p in NOT_COGNATES[lang]:
        return Bridge(word, lang, "other")
    if lang == "es" and p in lex.false_es:
        es, looks, means = lex.false_es[p]
        return Bridge(word, lang, "false_friend", looks, source="curated", note=f"{es} means {means}, not {looks}")
    if lang == "en" and p in lex.false_en:
        es, looks, means = lex.false_en[p]
        return Bridge(word, lang, "false_friend", es, source="curated",
                      note=f"careful: Spanish {es} looks like it but means {means}")
    table = lex.es_en if lang == "es" else lex.en_es
    forms = [(p, "")]
    if p.endswith("es") and len(p) > 5:
        forms.append((p[:-2], "es"))
    if p.endswith("s") and len(p) > 4:
        forms.append((p[:-1], "s"))
    for form, plural in forms:
        if form in table:
            a, b = table[form]
            es, en = (a, b) if lang == "es" else (b, a)
            other = en if lang == "es" else es
            used = _explain(es, en)
            kind = "identical" if R.plain(es) == R.plain(en) else "cognate"
            return Bridge(word, lang, kind, other, tuple(u for u in used if u != "accents" or kind != "identical")
                          , "curated")
    for form, plural in forms:
        found = _by_rules(form, lang, lex)
        if found:
            hit, used = found
            kind = "identical" if R.plain(hit) == form else "cognate"
            return Bridge(word, lang, kind, hit, used, "rules")
    return Bridge(word, lang, "other")


def detect_language(text: str) -> str:
    words = [w.lower() for w in WORD.findall(text)]
    es = sum(w in STOPWORDS["es"] for w in words) + 2 * sum(bool(re.search("[ñáéíóú¿¡]", w)) for w in words)
    en = sum(w in STOPWORDS["en"] for w in words)
    return "es" if es > en else "en"


def analyze(text: str, lang: str | None = None, lex: Lexicon | None = None) -> dict:
    """Mark every word of the text and score how much of it the learner can bridge."""
    lex = lex or lexicon()
    lang = lang or detect_language(text)
    tokens, cache = [], {}
    for m in WORD.finditer(text):
        w = m.group(0)
        key = w.lower()
        if key not in cache:
            cache[key] = lookup(w, lang, lex)
        b = cache[key]
        tokens.append(Bridge(w, lang, b.kind, b.other, b.rules, b.source, b.note, m.start(), m.end()))
    content = [t for t in tokens if t.kind != "function"]
    bridged = [t for t in content if t.is_bridge]
    rule_counts: dict[str, int] = {}
    seen = set()
    for t in bridged:
        if t.word.lower() in seen:
            continue
        seen.add(t.word.lower())
        for r in t.rules:
            if r in ("accents", "irregular"):
                continue
            r = R.LESSON_OF.get(r, r)
            rule_counts[r] = rule_counts.get(r, 0) + 1
    return {
        "lang": lang,
        "tokens": tokens,
        "content_words": len(content),
        "bridged": len(bridged),
        "coverage": len(bridged) / len(content) if content else 0.0,
        "false_friends": sorted({t.word.lower() for t in tokens if t.kind == "false_friend"}),
        "rules": sorted(rule_counts.items(), key=lambda kv: -kv[1]),
    }
