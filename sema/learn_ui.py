"""Learning mode window: see the Spanish-English bridges in a text, learn the rules, practice."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .learn import LANGUAGES, analyze, baseline
from .learn import rules as R
from .learn.lessons import check, lessons, practice

GREEN = "#1b7f3b"
RED = "#b3261e"
GREY = "#666666"
PAD = {"padx": 8, "pady": 4}


class LearnWindow:
    def __init__(self, root: tk.Tk, engine, text: str = ""):
        self.engine = engine
        self.cfg = engine.config
        prof = self.cfg.get("learning") or {"known": ["es"], "target": "en"}
        self.known = tk.StringVar(value=LANGUAGES[prof["known"][0]])
        self.target = tk.StringVar(value=LANGUAGES[prof["target"]])
        self._codes = {v: k for k, v in LANGUAGES.items() if k in ("es", "en")}
        self.result = None
        self.quiz, self.qi, self.score = [], 0, 0

        w = self.win = tk.Toplevel(root)
        w.title("Sema · Learn")
        w.geometry("780x620")
        w.attributes("-topmost", True)

        head = ttk.Frame(w, padding=(10, 8))
        head.pack(fill="x")
        ttk.Label(head, text="I know").pack(side="left")
        for var, label in ((self.known, None), (self.target, "and I'm learning")):
            if label:
                ttk.Label(head, text=label).pack(side="left", padx=(8, 0))
            box = ttk.Combobox(head, state="readonly", width=10, textvariable=var, values=list(self._codes))
            box.pack(side="left", padx=4)
            box.bind("<<ComboboxSelected>>", lambda e, v=var: self._profile_changed(v))
        self.baseline = ttk.Label(w, text="", foreground=GREY, wraplength=730, justify="left", padding=(10, 0))
        self.baseline.pack(fill="x")

        tabs = self.tabs = ttk.Notebook(w)
        tabs.pack(fill="both", expand=True, padx=8, pady=8)
        tabs.add(self._bridges_tab(tabs), text="Bridges in this text")
        tabs.add(self._lessons_tab(tabs), text="Rules")
        tabs.add(self._practice_tab(tabs), text="Practice")
        self._update_baseline()
        if text:
            self.load_text(text)

    # ----------------------------------------------------------------- profile
    def _profile_changed(self, changed):
        k, t = self._codes[self.known.get()], self._codes[self.target.get()]
        if k == t:  # picking the same language twice swaps the pair
            other = "en" if k == "es" else "es"
            (self.target if changed is self.known else self.known).set(LANGUAGES[other])
            k, t = self._codes[self.known.get()], self._codes[self.target.get()]
        self.cfg.set("learning", {"known": [k], "target": t})
        self._update_baseline()
        self._fill_lessons()

    def _update_baseline(self):
        k, t = self._codes[self.known.get()], self._codes[self.target.get()]
        b = baseline([k], t)
        self.baseline.configure(text=b["summary"] + (f"\nSource: {b['measures'][0]['source']}." if b["measures"] else ""))

    # ----------------------------------------------------------------- bridges
    def _bridges_tab(self, parent):
        f = ttk.Frame(parent, padding=6)
        bar = ttk.Frame(f)
        bar.pack(fill="x")
        ttk.Button(bar, text="Paste", command=self._paste).pack(side="left")
        ttk.Button(bar, text="Find bridges", command=lambda: self.load_text(self.text.get("1.0", "end"))).pack(
            side="left", padx=6)
        ttk.Button(bar, text="Read it aloud", command=lambda: self._say(self.text.get("1.0", "end"))).pack(side="left")
        self.summary = ttk.Label(f, text="Paste or select text in Spanish or English, then press Find bridges.",
                                 wraplength=720, justify="left")
        self.summary.pack(fill="x", pady=6)
        detail = ttk.Frame(f)
        detail.pack(side="bottom", fill="x", pady=(6, 0))
        self.detail = ttk.Label(detail, text="Green words are bridges you already know. Red ones are false friends. "
                                             "Click a word to see why.", wraplength=560, justify="left")
        self.detail.pack(side="left", fill="x", expand=True)
        self.hear = ttk.Button(detail, text="Hear both", state="disabled")
        self.hear.pack(side="right")
        self.text = tk.Text(f, wrap="word", height=10, font=("Segoe UI", 12), padx=8, pady=6, undo=True)
        self.text.pack(fill="both", expand=True)
        self.text.tag_configure("bridge", foreground=GREEN, underline=True)
        self.text.tag_configure("false", foreground=RED, underline=True)
        for tag in ("bridge", "false"):
            self.text.tag_bind(tag, "<Button-1>", self._clicked)
            self.text.tag_bind(tag, "<Enter>", lambda e: self.text.configure(cursor="hand2"))
            self.text.tag_bind(tag, "<Leave>", lambda e: self.text.configure(cursor="xterm"))
        return f

    def _paste(self):
        try:
            clip = self.win.clipboard_get()
        except tk.TclError:
            return
        self.load_text(clip)

    def load_text(self, text: str):
        text = text.strip()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        if not text:
            return
        self.result = r = analyze(text)
        for t in r["tokens"]:
            if t.is_bridge or t.kind == "false_friend":
                self.text.tag_add("bridge" if t.is_bridge else "false", f"1.0+{t.start}c", f"1.0+{t.end}c")
        other = "an English" if r["lang"] == "es" else "a Spanish"
        rules = ", ".join(f"{R.ALL_RULES[i].title} ({n})" for i, n in r["rules"][:4] if i in R.ALL_RULES)
        msg = (f"{r['coverage']:.0%} of the words here ({r['bridged']} of {r['content_words']}) have {other} "
               f"twin you can recognize.")
        if rules:
            msg += f" Rules at work: {rules}."
        if r["false_friends"]:
            msg += f" Watch out for {', '.join(r['false_friends'])}."
        self.summary.configure(text=msg)

    def _token_at(self, event):
        idx = self.text.index(f"@{event.x},{event.y}")
        offset = len(self.text.get("1.0", idx))
        for t in (self.result or {}).get("tokens", []):
            if t.start <= offset < t.end:
                return t
        return None

    def _clicked(self, event):
        t = self._token_at(event)
        if not t:
            return
        if t.kind == "false_friend":
            msg = f"⚠ {t.word}: false friend. {t.note[0].upper() + t.note[1:]}."
            pair = t.word
        else:
            names = [R.ALL_RULES[i].title for i in t.rules if i in R.ALL_RULES]
            why = "same word in both languages" if t.kind == "identical" else (
                "rules: " + ", ".join(names) if names else "related, no simple rule")
            msg = f"{t.word} ⇄ {t.other}   ({why})"
            if t.source == "rules":
                msg += "\nFound by the spelling rules, so it's a strong guess, not checked by hand."
            pair = f"{t.word}. {t.other}."
        self.detail.configure(text=msg)
        self.hear.configure(state="normal", command=lambda: self._say(pair))

    def _say(self, text: str):
        if text.strip():
            self.engine.speak(text.strip(), source="learn")

    # ----------------------------------------------------------------- lessons
    def _lessons_tab(self, parent):
        f = ttk.Frame(parent, padding=6)
        ttk.Label(f, text="Learn a rule once and you know every word it covers. Most useful rules first.",
                  foreground=GREY).pack(fill="x")
        body = ttk.Frame(f)
        body.pack(fill="both", expand=True, pady=6)
        self.lesson_list = tk.Listbox(body, width=32, activestyle="none", font=("Segoe UI", 11))
        self.lesson_list.pack(side="left", fill="y")
        self.lesson_list.bind("<<ListboxSelect>>", lambda e: self._show_lesson())
        right = ttk.Frame(body, padding=(10, 0))
        right.pack(side="left", fill="both", expand=True)
        self.lesson_tip = ttk.Label(right, text="", wraplength=380, justify="left", font=("Segoe UI", 11))
        self.lesson_tip.pack(fill="x")
        self.lesson_words = tk.Text(right, height=14, wrap="word", font=("Segoe UI", 11), relief="flat")
        self.lesson_words.pack(fill="both", expand=True, pady=6)
        btns = ttk.Frame(right)
        btns.pack(fill="x")
        ttk.Button(btns, text="Hear examples", command=self._hear_lesson).pack(side="left")
        ttk.Button(btns, text="Practice this rule", command=self._practice_selected).pack(side="left", padx=6)
        self._fill_lessons()
        return f

    def _fill_lessons(self):
        self._lessons = lessons()
        self.lesson_list.delete(0, "end")
        for l in self._lessons:
            self.lesson_list.insert("end", f"{l['title']}  ·  {l['count']} words")
        self.lesson_list.selection_set(0)
        self._show_lesson()

    def _selected_lesson(self):
        sel = self.lesson_list.curselection()
        return self._lessons[sel[0] if sel else 0]

    def _show_lesson(self):
        l = self._selected_lesson()
        es_first = self._codes[self.known.get()] == "es"
        self.lesson_tip.configure(text=l["tip"])
        self.lesson_words.configure(state="normal")
        self.lesson_words.delete("1.0", "end")
        for es, en in l["pairs"]:
            a, b = (es, en) if es_first or l["id"] == "false_friends" else (en, es)
            self.lesson_words.insert("end", f"{a}  →  {b}\n")
        self.lesson_words.configure(state="disabled")

    def _hear_lesson(self):
        l = self._selected_lesson()
        self._say(" ".join(f"{es}. {en}." for es, en in l["pairs"][:5]))

    def _practice_selected(self):
        self.start_practice(self._selected_lesson()["id"])
        self.tabs.select(2)

    # ----------------------------------------------------------------- practice
    def _practice_tab(self, parent):
        f = ttk.Frame(parent, padding=16)
        self.q_title = ttk.Label(f, text="Pick a rule in the Rules tab and press Practice this rule.",
                                 foreground=GREY, wraplength=700)
        self.q_title.pack(fill="x")
        self.q_prompt = ttk.Label(f, text="", font=("Segoe UI Semibold", 22))
        self.q_prompt.pack(pady=(20, 6))
        self.q_hint = ttk.Label(f, text="", foreground=GREY)
        self.q_hint.pack()
        self.answer = tk.StringVar()
        entry = ttk.Entry(f, textvariable=self.answer, font=("Segoe UI", 14), width=28, justify="center")
        entry.pack(pady=12)
        entry.bind("<Return>", lambda e: self._check())
        btns = ttk.Frame(f)
        btns.pack()
        ttk.Button(btns, text="Check", command=self._check).pack(side="left", padx=4)
        ttk.Button(btns, text="Hear it", command=lambda: self.quiz and self._say(self.quiz[self.qi]["prompt"])).pack(
            side="left", padx=4)
        ttk.Button(btns, text="Next", command=self._next).pack(side="left", padx=4)
        self.q_feedback = ttk.Label(f, text="", font=("Segoe UI", 12), wraplength=700)
        self.q_feedback.pack(pady=12)
        return f

    def start_practice(self, lesson_id: str):
        self.quiz = practice(lesson_id, known=self._codes[self.known.get()])
        self.qi, self.score = 0, 0
        lesson = next(l for l in self._lessons if l["id"] == lesson_id)
        learning = self.target.get() if lesson_id != "false_friends" else "English"
        self.q_title.configure(text=f"{lesson['title']}: write the word in {learning}.", foreground="")
        self._show_question()

    def _show_question(self):
        q = self.quiz[self.qi]
        self.q_prompt.configure(text=q["prompt"])
        self.q_hint.configure(text=f"Hint: {q['hint']}   ·   {self.qi + 1} of {len(self.quiz)}")
        self.answer.set("")
        self.q_feedback.configure(text="")
        self._answered = False

    def _check(self):
        if not self.quiz or self._answered:
            return
        q = self.quiz[self.qi]
        ok = check(self.answer.get(), q["answer"])
        self._answered = True
        self.score += ok
        self.q_feedback.configure(text=("✓ Right: " if ok else "✗ It's ") + q["answer"],
                                  foreground=GREEN if ok else RED)
        self._say(q["answer"].split("(")[0].split(",")[0])

    def _next(self):
        if not self.quiz:
            return
        if self.qi + 1 < len(self.quiz):
            self.qi += 1
            self._show_question()
        else:
            self.q_prompt.configure(text=f"{self.score} / {len(self.quiz)}")
            self.q_hint.configure(text="Done. Pick another rule, or press Practice this rule again.")
            self.q_feedback.configure(text="")
            self.quiz = []
