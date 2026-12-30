"""Build a single-file browser preview of the learning page (no Sema app needed).
Read mode in the preview uses only the built-in word lists. Output: dist/learn-preview.html"""
import sys, json, asyncio
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sema.learn import baseline
from sema.learn.lessons import FAMILIES, THEMES, lessons, links
from sema.learn.rules import ALL_RULES, LESSON_OF
from sema.learn.data_everyday import EVERYDAY
from sema.learn.data_es_en import STOPWORDS
data = {"lessons": lessons(), "families": [{"id": f, "label": l} for f, l, _ in FAMILIES],
        "rules": {r.id: {"title": r.title, "tip": r.tip} for r in ALL_RULES.values()},
        "baseline": {"es": baseline(["es"], "en"), "en": baseline(["en"], "es")},
        "profile": {"known": ["es"], "target": "en"}, "lessonOf": LESSON_OF, "links": links(),
        "everyday": EVERYDAY, "themes": [{"id": t, "label": l, "why": w} for t, l, w in THEMES], "inbox": ""}
stop = {k: sorted(v) for k, v in STOPWORDS.items()}
src = open(str(ROOT / "sema/learn/web/index.html"), encoding="utf-8").read()
shim = """
/* ---------- Preview only: the Sema app is not running, so data is built in and
   Read mode matches words against the built-in word lists in the browser. ---------- */
const PREVIEW=%s, STOP=%s;
function previewAnalyze(text){
  const p=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase();
  const es={},en={},ffEs={},ffEn={};
  for(const l of PREVIEW.lessons){
    if(l.id==="false_friends"){for(const [s,m] of l.pairs){ffEs[p(s)]={s,m,looks:l.looks[s]};ffEn[p(l.looks[s])]={s,m,looks:l.looks[s]}}continue}
    const rid=["same","irregular"].includes(l.id)?null:l.id;
    for(const [s,e] of l.pairs){const k=p(s),j=p(e);(es[k]=es[k]||{o:e,r:[]});if(rid)es[k].r.push(rid);(en[j]=en[j]||{o:s,r:[]});if(rid)en[j].r.push(rid);es[k].same=en[j].same=k===j}
  }
  for(const [e,s,kind,group,rules] of PREVIEW.everyday){if(kind!=="twin")continue;const k=p(s),j=p(e),r=rules?rules.split(","):[];es[k]=es[k]||{o:e,r};en[j]=en[j]||{o:s,r};es[k].same=en[j].same=k===j}
  const words=[...text.matchAll(/[\\p{L}]+/gu)];
  const lw=words.map(m=>m[0].toLowerCase());
  const lang=lw.filter(w=>STOP.es.includes(w)).length+2*lw.filter(w=>/[ñáéíóú]/.test(w)).length>lw.filter(w=>STOP.en.includes(w)).length?"es":"en";
  const dict=lang==="es"?es:en,ff=lang==="es"?ffEs:ffEn;
  const tokens=words.map(m=>{
    const w=m[0],k=p(w),t={word:w,start:m.index,end:m.index+w.length,kind:"other",other:"",rules:[],source:"curated",note:""};
    if(STOP[lang].includes(w.toLowerCase())||k.length<3){t.kind="function";return t}
    if(ff[k]){const f=ff[k];t.kind="false_friend";t.other=lang==="es"?f.looks:f.s;t.note=lang==="es"?`${f.s} means ${f.m}, not ${f.looks}`:`careful: Spanish ${f.s} looks like it but means ${f.m}`;return t}
    for(const f of [k,k.replace(/es$/,""),k.replace(/s$/,"")]){const d=dict[f];if(d){t.kind=d.same?"identical":"cognate";t.other=d.o;t.rules=(d.r.length?d.r:["irregular"]).map(id=>({id,title:(PREVIEW.rules[id]||{}).title||id}));return t}}
    return t});
  const content=tokens.filter(t=>t.kind!=="function"),bridged=content.filter(t=>t.kind==="cognate"||t.kind==="identical");
  return {lang,tokens:tokens.filter(t=>t.kind!=="function"),content_words:content.length,bridged:bridged.length,coverage:content.length?bridged.length/content.length:0,
    false_friends:[...new Set(tokens.filter(t=>t.kind==="false_friend").map(t=>t.word.toLowerCase()))].sort(),rules:[]};
}
const realApi=api;
api=(path,body)=>path==="/learn/data"?Promise.resolve(JSON.parse(JSON.stringify(PREVIEW)))
  :path==="/learn/analyze"?Promise.resolve(previewAnalyze(body.text))
  :path==="/speak"?Promise.reject(new Error("preview")):Promise.resolve({});
""" % (json.dumps(data, ensure_ascii=False), json.dumps(stop, ensure_ascii=False))
src = src.replace("const api=(path,body)=>", "let api=(path,body)=>")
src = src.replace("/* ---------- speech:", shim + "\n/* ---------- speech:", 1)
src = src.replace("<title>Sema · Learn</title>", '<title>Sema · Learn (preview)</title>\n<meta name="claude:search" content="A preview of the Sema learning app for Spanish and English speakers. It shows how many common words the two languages share, lets you drill into shared and different words, draws each word pair letter by letter, and has a rule map, a reading view and a practice quiz. It looks like a zoomable reference app with serif titles and colored word grids.">')
src = src.replace('<div class="brand">Sema<small>Learn</small></div>', '<div class="brand">Sema<small>Learn · preview</small></div>')
src = src.replace('let lastText=store.get("text","");', 'let lastText=store.get("text","La educación es la herramienta más importante para transformar la sociedad. Los estudiantes de la universidad estudian historia, biología y filosofía con mucha curiosidad. El presidente anunció una nueva política económica, pero muchas personas están preocupadas por la inflación. Mi hermana está embarazada y actualmente trabaja en una librería.");')
out = ROOT / "dist" / "learn-preview.html"; out.parent.mkdir(exist_ok=True)
out.write_text(src, encoding="utf-8")
print(len(src))
