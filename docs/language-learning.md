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

In the desktop app: **Alt+Shift+L** on a selection, or the tray menu, opens the learning page (`sema/learn/web/index.html`) in an Edge app window. Sema's local server serves the page at `http://127.0.0.1:51789/learn`, and the pairing code is passed in the address. The page uses Selah's design language: Gloock, Figtree and JetBrains Mono fonts, lapis and gold accents, one color per family, mono breadcrumbs and eyebrows.

- **Overlap (default):** the 1,000 most common English words (`data_everyday.py`, wordfreq ranking with inflections folded, then sorted by hand) split into 300 twins, 9 false friends and 691 different words. The split bar and a 1,000-square grid drill into the shared side (by rule family) and the different side (by theme: grammar words, actions, describing words, people, time and numbers, things and places, each with why it differs), down to one word drawn letter by letter with lines between shared letters.
- **Map, zoom level Z0:** every rule as a card, grouped by family, with one square per word. The strip at the bottom covers every rule; drag across it to fly from rule to rule.
- **Rule, Z1:** the rule with an animated example, progress, its words, and "most connected rules", meaning rules that often work together on one word.
- **Word, Z2:** the pair at display size with the changing part highlighted, the rule's explanation, and "Hear both".
- **Read:** paste text, or arrive with the selection. Bridges are underlined in their family's color; false friends are red and dashed.
- **Practice:** a daily plan (1, 2 or 3 rules a day), a streak, and a quiz per rule. Progress is saved in the page's local storage.

Audio goes through Sema's own voice (`POST /speak`). If that fails, the browser's voice is used.

Endpoints: `GET /learn` (the page), `GET /learn/data`, `POST /learn/analyze`, `POST /learn/profile`.

## Not done yet

- Verb forms are matched only in the infinitive and past participle (explican, aumenta are missed).
- Not yet run on Windows; the logic is covered by `tests/test_learn.py`.
- Open: combine several known languages (Spanish + Italian toward French) and score grammar separately.

## Learn while you listen (`sema/learn/listen.py`)

Borrowed from Selah's habit of keeping study tools next to the text. When Sema reads a text in the language you are learning (the direction set on the learning page), it underlines every word you can already recognize, in its rule family's color, as each sentence is read. False friends get a red wavy line. Words in your own language are never underlined.

- **Chrome and Edge extension:** the underlines build up on the page sentence by sentence. Hover an underlined word to see its twin and the rule ("universidad = university · -dad → -ty", or the false friend's real meaning). A chip on the reading bar says how much of the text you already know ("56% you know"). Esc clears the lines once reading has stopped; the bar's ✕ clears them too. This needs the desktop app running and paired, because the word analysis runs there. It works with both the app's voices and the browser's own voice.
- **Desktop app (Word, Outlook, PDFs, OCR):** the mini player shows the sentence being read with the same colored underlines.
- **Switch:** tray menu → "Learn while you listen" (on by default), stored as `learn_while_listening` in the config.
- **API:** `POST /learn/marks` with `{"segments": [{"id", "text"}]}` returns the marks per sentence, with character offsets, family, color and a one-line hint. The language is decided once on the whole reading, so a short quote in another language doesn't flip it.
