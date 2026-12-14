"""Offline diagnostic for lexical matching only. Never an answer score."""
import math, re, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STOP=set("a an are at as after and about before can by cold brew coffee does do for have how i in is it keep many me my of on once or should the to use what when where with will you your ke mein aur kitne hain".split())
BASE={'khulne':'opened','pahunchne':'delivery'}
FIX={'open':'opened','opening':'opened','fridge':'refrigerated','dispatch':'ship',
     'store':'storage','compared':'compare','bottles':'bottle','grind':'ground',
     'straining':'strain','size':'ml','degree':'refrigerated','cost':'price'}
def words(s,fix):
    mapping=BASE|FIX if fix else BASE
    return {mapping.get(t,t) for t in re.findall(r'[a-z0-9]+',s.lower()) if t not in STOP}
def rank(q,fix):
    entries=[json.loads(p.read_text(encoding='utf-8')) for p in sorted((ROOT/'kb').glob('*.json'))]
    docs={e['id']:words(e['topic']+' '+e['text'],fix) for e in entries}
    terms=words(q,fix)
    weights={w:1+math.log((len(docs)+1)/(1+sum(w in d for d in docs.values()))) for w in terms}
    scores={k:sum(weights[t] for t in sorted(v & terms)) for k,v in docs.items()}
    return sorted((k for k in docs if scores[k]>0),key=lambda k:(-scores[k],k))[:3]
if __name__=='__main__':
    for i,q in enumerate((ROOT/'eval/questions.txt').read_text(encoding='utf-8').splitlines(),1):
        print(i, rank(q,False),rank(q,True))
