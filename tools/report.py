"""Recompute one paired table from accepted rows. Standard library only."""
import csv, json, sys, hashlib
from pathlib import Path
from decimal import Decimal as D
ROOT=Path(__file__).resolve().parents[1]
ARMS=('baseline','optimized')

def check(ok,message):
    if not ok:
        raise ValueError(message)

def digests(root=ROOT):
    paths=[root/'eval/questions.txt',root/'eval/expected.md',*sorted((root/'kb').glob('*.json'))]
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in paths}

def amount(v):
    d=D(str(v))
    check(d.is_finite() and d>=0,'invalid number')
    return d

def usd(row,manifest):
    i,c,o=(row[k] for k in ('input_tokens','cached_input_tokens','output_tokens'))
    check(all(type(v) is int and v>=0 for v in (i,c,o)) and c<=i,'invalid or missing usage')
    return ((i-c)*amount(manifest['input_rate'])+c*amount(manifest['cached_rate'])+
            o*amount(manifest['output_rate']))/1_000_000

def summarize(rows,grades,manifest,questions):
    check(len(questions)==len(set(questions))==len(grades)==15 and len(rows)==30,'expected 15 pairs')
    fx=amount(manifest['inr_per_usd'])
    check(fx>0 and amount(manifest['input_rate'])>0 and amount(manifest['output_rate'])>0,'rates')
    for name in ('model_id','price_source','price_date','fx_source','fx_date','run_id','settings'):
        check(manifest[name],name)
    data={}
    for r in rows:
        a,i=r['arm'],r['question_id']
        check(a in ARMS and type(i) is int and 1<=i<=15 and (a,i) not in data,'duplicate or invalid key')
        check(r['question']==questions[i-1] and r['answer'].strip() and r['error'] is None,'invalid answer')
        check(r['run_id']==manifest['run_id'] and r['route'].strip(),'run or route')
        check(amount(r['elapsed_s'])>0,'missing time')
        calls=r['provider_calls']
        check(type(calls) is int and calls in (0,1),'invalid call count')
        cost=usd(r,manifest)*fx
        if calls:
            check(r['model_id']==manifest['model_id'] and r['input_tokens']>0 and r['output_tokens']>0,'provider row')
        else:
            check(a=='optimized' and r['input_tokens']==r['output_tokens']==0 and
                  r['route'] in ('health','tracking','unsupported','health_tracking','clarify') and
                  r['model_id'] is None,'invalid local row')
        data[a,i]=dict(r,inr=cost)
    seen=set()
    for g in grades:
        i=int(g['question_id'])
        check(i not in seen and 1<=i<=15,'grade ID')
        seen.add(i)
        for a in ARMS:
            value=g[a+'_good']
            check(value in ('0','1') and (value=='1' or g[a+'_reason'].strip()),'ungraded or missing reason')
            data[a,i]['good']=int(value)
    ids=range(1,16)
    out=['| Version | Avg input | Avg output | Est. INR / 1,000 | Avg seconds | Good / 15 |',
         '|---|---:|---:|---:|---:|---:|']
    for a in ARMS:
        def total(k):
            return sum(amount(data[a,i][k]) for i in ids)
        out.append(f"| {a} | {total('input_tokens')/15:.2f} | {total('output_tokens')/15:.2f} | "
                   f"{total('inr')*1000/15:.4f} | {total('elapsed_s')/15:.4f} | {int(total('good'))}/15 |")
    for name,delta in [('Regressed',-1),('Improved',1)]:
        out.append(name+' IDs = '+str([i for i in ids if data['optimized',i]['good']-data['baseline',i]['good']==delta]))
    for calls,label in [(0,'Local'),(1,'Model')]:
        subset=[i for i in ids if data['optimized',i]['provider_calls']==calls]
        diff=sum((data['baseline',i]['inr']-data['optimized',i]['inr'] for i in subset),D(0))
        tokens=sum(data['baseline',i]['input_tokens']-data['optimized',i]['input_tokens'] for i in subset)
        out.append(f'{label} group {subset} | control minus optimized for this sample = INR {diff:.8f}, {tokens} input tokens')
    return '\n'.join(out)

def report(path):
    def load(name):
        return (path/name).read_text(encoding='utf-8-sig')
    manifest=json.loads(load('manifest.json'))
    check(manifest['hashes']==digests(),'fixtures changed. Check out the recorded revision to reproduce.')
    rows=[json.loads(line) for line in load('records.jsonl').splitlines()]
    with (path/'grades.csv').open(encoding='utf-8-sig',newline='') as f:
        grades=list(csv.DictReader(f))
    return summarize(rows,grades,manifest,(ROOT/'eval/questions.txt').read_text(encoding='utf-8').splitlines())

if __name__=='__main__':
    print(report(Path(sys.argv[1])))
