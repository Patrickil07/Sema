# Sema: Language-Learning Mode

Status: **first version built, Spanish ⇄ English only** (2026-12-30). Scope is Engine 1 only (Patrick, 2026-10-19).

## Concept

Sema's second function teaches a new language by leveraging its similarity to a language the user already knows (**intercomprehension**). Instead of teaching the target language from scratch, the app maps the overlaps between the user's **baseline language** and **target language**, in either direction, and teaches **the rules of divergence** rather than individual words.

## Engine 1: the Lexical Distance Matrix (`sema/learn/matrix.py`)

The user picks the language they know and the one they are learning. The matrix returns the head start, with its source:

| Pair | Figure | Source |
|---|---|---|
| Spanish → English | 34% of everyday English words (General Service List, 772 words) and ~75% of academic words (Academic Word List, 426 words) have a Spanish cognate | Lubliner & Hiebert (2011), *Bilingual Research Journal* 34:76-93 |
| Spanish - Portuguese / Italian / French | 89% / 82% / 75% lexical similarity | Ethnologue, via Wikipedia "Lexical similarity" |
| English - German / French / Portuguese | 60% / 27% / 20% | Ethnologue, same table |

Ethnologue publishes no English-Spanish figure, so Spanish-English uses the cognate counts above instead. The 82% figure in the original pitch is Spanish-Italian, not Spanish-French. Only Spanish ⇄ English has rules and word data; the other pairs show the figure only.

## The similarity map (`sema/learn/rules.py`, `data_es_en.py`)

- **About 45 rules of divergence**: endings (-ción → -tion, -dad → -ty, -mente → -ly, -oso → -ous, -ario → -ary, -ico → -ic/-ical, -ivo → -ive, -izar → -ize, -ar → -ate, ...), beginnings (es- + consonant → s-, des- → dis-), and spellings (f → ph, t → th, i → y, c → ch, cu → qu, single → double letters, inm- → imm-, accents).
- **253 hand-checked cognate pairs**; the rules explain 226 of them (89%). The other 27 (ciudad → city, calidad → quality) are taught as "look-alikes to memorize".
- **51 false friends** with their real meaning.
- With the optional `wordfreq` lists (40,000 words per language) the rules also find cognates outside the curated list. Guards stop loanwords, names and chance look-alikes: the match must change spelling by a real rule, and both words must be about equally common in their languages.

On two test paragraphs (the same news text in each language) about half of the content words are bridges: 56% of the Spanish one and 47% of the English one.

## Where it lives

In the desktop app: **Alt+Shift+L** on a selection, or the tray menu, opens the Learn window (`sema/learn_ui.py`) with three tabs: *Bridges in this text*, *Rules*, *Practice*. Words and examples are spoken with the current Sema voice. The browser bridge has `POST /learn/analyze` so the extension can show bridges on web pages later.

## Not done yet

- Verb forms are matched only in the infinitive and past participle (explican, aumenta are missed).
- Not yet run on Windows; the logic is covered by `tests/test_learn.py`.
- Open: combine several known languages (Spanish + Italian toward French) and score grammar separately.
