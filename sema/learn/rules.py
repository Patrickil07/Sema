"""The rules of divergence between Spanish and English.

Each rule says how a Spanish spelling turns into the English one. Learning a
rule unlocks every word it covers, which is the point of the learning mode:
teach the pattern once instead of hundreds of flashcards.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rule:
    id: str
    es: str            # Spanish ending/beginning ("" for spelling-only rules)
    en: str            # English counterpart
    title: str
    tip: str
    kind: str = "suffix"   # suffix | prefix | spelling
    min_stem: int = 3      # letters that must remain before a suffix


# Endings, longest first so "-ificar" wins over "-ar".
SUFFIX_RULES = [
    Rule("amente-ly", "amente", "ly", "-mente → -ly", "Adverbs: rápidamente → rapidly, exactamente → exactly.", min_stem=4),
    Rule("mente-ly", "mente", "ly", "-mente → -ly", "Adverbs: rápidamente → rapidly, totalmente → totally.", min_stem=4),
    Rule("ificar-ify", "ificar", "ify", "-ificar → -ify", "Verbs: simplificar → simplify, clasificar → classify.", min_stem=2),
    Rule("cion-tion", "cion", "tion", "-ción → -tion", "Nouns: nación → nation, información → information. Hundreds of words.", min_stem=1),
    Rule("sion-sion", "sion", "sion", "-sión → -sion", "Same ending: decisión → decision, televisión → television.", min_stem=2),
    Rule("cional-tional", "cional", "tional", "-cional → -tional", "internacional → international, tradicional → traditional.", min_stem=1),
    Rule("dad-ty", "dad", "ty", "-dad → -ty", "Nouns: universidad → university, sociedad → society.", min_stem=3),
    Rule("tad-ty", "tad", "ty", "-tad → -ty", "Nouns: libertad → liberty, dificultad → difficulty.", min_stem=3),
    Rule("encia-ence", "encia", "ence", "-encia → -ence", "Nouns: experiencia → experience, ciencia → science.", min_stem=2),
    Rule("ancia-ance", "ancia", "ance", "-ancia → -ance", "Nouns: importancia → importance, distancia → distance.", min_stem=2),
    Rule("cio-ce", "cio", "ce", "-cio → -ce", "espacio → space, servicio → service, silencio → silence.", min_stem=3),
    Rule("cia-cy", "cia", "cy", "-cia → -cy", "Nouns: democracia → democracy, farmacia → pharmacy.", min_stem=3),
    Rule("ario-ary", "ario", "ary", "-ario → -ary", "necesario → necessary, diccionario → dictionary.", min_stem=2),
    Rule("aria-ary", "aria", "ary", "-aria → -ary", "Feminine form: primaria → primary, secundaria → secondary.", min_stem=2),
    Rule("ioso-ous", "ioso", "ous", "-oso → -ous", "nervioso → nervous.", min_stem=3),
    Rule("oso-ous", "oso", "ous", "-oso → -ous", "Adjectives: famoso → famous, nervioso → nervous.", min_stem=3),
    Rule("osa-ous", "osa", "ous", "-osa → -ous", "Feminine form: famosa → famous.", min_stem=3),
    Rule("ista-ist", "ista", "ist", "-ista → -ist", "People: artista → artist, turista → tourist.", min_stem=2),
    Rule("ismo-ism", "ismo", "ism", "-ismo → -ism", "Ideas: turismo → tourism, capitalismo → capitalism.", min_stem=2),
    Rule("ante-ant", "ante", "ant", "-ante → -ant", "importante → important, elegante → elegant.", min_stem=3),
    Rule("iante-ent", "iante", "ent", "-iante → -ent", "estudiante → student.", min_stem=3),
    Rule("ente-ent", "ente", "ent", "-ente → -ent", "diferente → different, presidente → president.", min_stem=3),
    Rule("ico-ical", "ico", "ical", "-ico → -ical", "práctico → practical, político → political.", min_stem=3),
    Rule("ica-ical", "ica", "ical", "-ica → -ical", "Feminine form: práctica → practical.", min_stem=3),
    Rule("ico-ic", "ico", "ic", "-ico → -ic", "público → public, eléctrico → electric.", min_stem=3),
    Rule("ica-ic", "ica", "ic", "-ica → -ic", "música → music, lógica → logic.", min_stem=3),
    Rule("ivo-ive", "ivo", "ive", "-ivo → -ive", "activo → active, positivo → positive.", min_stem=2),
    Rule("iva-ive", "iva", "ive", "-iva → -ive", "Feminine form: creativa → creative.", min_stem=2),
    Rule("ura-ure", "ura", "ure", "-ura → -ure", "cultura → culture, aventura → adventure.", min_stem=3),
    Rule("izar-ize", "izar", "ize", "-izar → -ize", "Verbs: organizar → organize, modernizar → modernize.", min_stem=3),
    Rule("ia-y", "ia", "y", "-ía / -ia → -y", "familia → family, biología → biology, historia → history.", min_stem=3),
    Rule("io-ious", "io", "ious", "-io → -ious", "serio → serious, vario → various.", min_stem=3),
    Rule("ulo-le", "ulo", "le", "-ulo → -le", "artículo → article, vehículo → vehicle, título → title.", min_stem=3),
    Rule("io-y", "io", "y", "-io → -y", "estudio → study, remedio → remedy.", min_stem=3),
    Rule("ado-ated", "ado", "ated", "-ado → -ated", "Past forms: complicado → complicated, educado → educated.", min_stem=3),
    Rule("ado-ed", "ado", "ed", "-ado → -ed", "Past forms: organizado → organized, formado → formed.", min_stem=3),
    Rule("ido-ed", "ido", "ed", "-ido → -ed", "Past forms: preferido → preferred, decidido → decided.", min_stem=3),
    Rule("ro-er", "ro", "er", "-tro → -ter", "centro → center, teatro → theater, metro → meter.", min_stem=3),
    Rule("ar-ate", "ar", "ate", "-ar → -ate", "Verbs: celebrar → celebrate, comunicar → communicate.", min_stem=3),
    Rule("ar-e", "ar", "e", "-ar → -e", "Verbs: preparar → prepare, usar → use.", min_stem=2),
    Rule("ar-", "ar", "", "drop -ar", "Verbs: visitar → visit, considerar → consider.", min_stem=3),
    Rule("er-", "er", "", "drop -er", "Verbs: responder → respond, defender → defend.", min_stem=3),
    Rule("ir-e", "ir", "e", "-ir → -e", "Verbs: describir → describe, servir → serve.", min_stem=3),
    Rule("ir-", "ir", "", "drop -ir", "Verbs: insistir → insist, permitir → permit.", min_stem=3),
    Rule("o-e", "o", "e", "-o / -a → -e", "minuto → minute, plato → plate.", min_stem=3),
    Rule("a-e", "a", "e", "-o / -a → -e", "escena → scene, tema → theme.", min_stem=2),
    Rule("o-", "o", "", "drop the final vowel", "producto → product, momento → moment, problema → problem.", min_stem=3),
    Rule("a-", "a", "", "drop the final vowel", "persona → person, planta → plant.", min_stem=3),
    Rule("e-", "e", "", "drop the final vowel", "parte → part, presente → present.", min_stem=3),
]

PREFIX_RULES = [
    Rule("es-s", "es", "s", "es- + consonant → s-", "Spanish adds an e before s + consonant: escuela → school, estudiante → student, especial → special.", kind="prefix"),
    Rule("des-dis", "des", "dis", "des- → dis-", "desastre → disaster, desorden → disorder.", kind="prefix"),
]

# Spelling differences inside the word. English kept Greek and Latin spellings
# that Spanish simplified.
SPELLING_RULES = [
    Rule("f-ph", "f", "ph", "f → ph", "Greek words: foto → photo, filosofía → philosophy, teléfono → telephone.", kind="spelling"),
    Rule("t-th", "t", "th", "t → th", "Greek words: teatro → theater, método → method, tema → theme.", kind="spelling"),
    Rule("i-y", "i", "y", "i → y", "Greek words: sistema → system, tipo → type, ritmo → rhythm.", kind="spelling"),
    Rule("double", "", "", "single → double letters", "English often doubles consonants Spanish keeps single: posible → possible, comisión → commission.", kind="spelling"),
    Rule("cu-qu", "cu", "qu", "cu → qu", "cuestión → question, cuarto → quarter.", kind="spelling"),
    Rule("c-ch", "c", "ch", "c → ch", "Greek words: tecnología → technology, carácter → character.", kind="spelling"),
    Rule("nm-mm", "nm", "mm", "inm- → imm-", "inmediato → immediate, inmigrante → immigrant.", kind="spelling"),
    Rule("accents", "", "", "accents disappear", "English has no written accents: público → public, música → music.", kind="spelling"),
]

ALL_RULES = {r.id: r for r in SUFFIX_RULES + PREFIX_RULES + SPELLING_RULES}
# Rules shown to the learner as one lesson even though the matcher splits them.
LESSON_OF = {"amente-ly": "mente-ly", "ioso-ous": "oso-ous", "osa-ous": "oso-ous", "aria-ary": "ario-ary", "ica-ical": "ico-ical", "ica-ic": "ico-ic",
             "iva-ive": "ivo-ive", "a-e": "o-e", "a-": "o-", "e-": "o-"}
VOWELS = set("aeiou")


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def plain(word: str) -> str:
    return strip_accents(word.lower())


def skeleton(word: str, lang: str = "") -> str:
    """Spelling-insensitive key, so photo/foto, system/sistema, possible/posible meet.

    Greek spellings (ph, th, ch, rh, y) fold to the Spanish ones, and "nm" folds
    to "mm" (inmediato / immediate). Both languages fold the same way, because
    a candidate made by the rules is half Spanish, half English."""
    w = plain(word)
    for a, b in (("ph", "f"), ("th", "t"), ("rh", "r"), ("ch", "c"), ("y", "i"), ("k", "c"),
                 ("qu", "cu"), ("nm", "m")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


def es_to_en_candidates(word: str) -> list[tuple[str, tuple[str, ...]]]:
    """Possible English spellings of a Spanish word, each with the rules used."""
    w = plain(word)
    starts = [(w, ())]
    for p in PREFIX_RULES:
        if w.startswith(p.es) and len(w) > len(p.es) + 2 and (p.id != "es-s" or w[len(p.es)] not in VOWELS):
            starts.append((p.en + w[len(p.es):], (p.id,)))
    out = []
    for base, used in starts:
        out.append((base, used))
        for r in SUFFIX_RULES:
            if base.endswith(r.es) and len(base) - len(r.es) >= r.min_stem:
                out.append((base[: len(base) - len(r.es)] + r.en, used + (r.id,)))
    return out


def en_to_es_candidates(word: str) -> list[tuple[str, tuple[str, ...]]]:
    """Possible Spanish spellings of an English word (the rules run backwards)."""
    w = plain(word)
    starts = [(w, ())]
    for p in PREFIX_RULES:
        if w.startswith(p.en) and len(w) > len(p.en) + 2 and (p.id != "es-s" or w[len(p.en)] not in VOWELS):
            starts.append((p.es + w[len(p.en):], (p.id,)))
    out = []
    for base, used in starts:
        out.append((base, used))
        for r in SUFFIX_RULES:
            if (not r.en or base.endswith(r.en)) and len(base) - len(r.en) >= r.min_stem:
                stem = base[: len(base) - len(r.en)] if r.en else base
                out.append((stem + r.es, used + (r.id,)))
    return out


def spelling_rules(es: str, en: str) -> tuple[str, ...]:
    """Which in-word spelling rules separate two words that share a skeleton."""
    a, b = plain(es), plain(en)
    found = []
    if "ph" in b and "f" in a:
        found.append("f-ph")
    if "th" in b.replace("ph", "") and "th" not in a:
        found.append("t-th")
    if "y" in b[:-1] and "y" not in a:
        found.append("i-y")
    if "qu" in b and "cu" in a:
        found.append("cu-qu")
    if re.search(r"[^s]ch", "#" + b) and "ch" not in a:
        found.append("c-ch")
    if "nm" in a and "mm" in b:
        found.append("nm-mm")
    if re.search(r"([^aeioum])\1", b) and not re.search(r"([^aeiou])\1", a):
        found.append("double")
    if es.lower() != a:
        found.append("accents")
    return tuple(found)
