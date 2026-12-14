"""Run python -X utf8 -m unittest -v from the repo root. No paid calls."""
import csv,json,shutil,tempfile,unittest
from pathlib import Path
from datetime import timedelta,timezone
from decimal import Decimal
from catalog import ROOT,read,sync,active,offer_window
from tools.check_starter import audit
from tools.report import summarize,usd,digests,report

class Inputs(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        # Only fixtures are copied. Neither private configuration nor logs are read.
        for d in ['kb','products','config','eval','docs','prompts','tools','.claude/skills']:
            shutil.copytree(ROOT/d,self.root/d,ignore=shutil.ignore_patterns('__pycache__'))
        for p in ['baseline.py','CLAUDE.md','START-HERE.md','.env.example','AI_NOTES.md']:
            shutil.copyfile(ROOT/p,self.root/p)

    def edit(self,f,a,b):
        p=self.root/f
        src=p.read_text(encoding='utf-8')
        self.assertIn(a,src)
        p.write_text(src.replace(a,b),encoding='utf-8')

    def test_starter(self):
        audit(self.root)
        if 'raise NotImplementedError' in (self.root/'baseline.py').read_text(encoding='utf-8'):
            self.edit('baseline.py','raise NotImplementedError','return "fixture", 8, 1')
        audit(self.root)

    def test_mutations(self):
        for file,a,b in [('kb/kb-001.json','7 days','70 days'),
                         ('baseline.py','Never give medical advice.', 'Placeholder.'),
                         ('eval/expected.md','₹540 sale','₹450 sale'),
                         ('products/classic.json','1.2 litres','12 litres'),
                         ('config/offer.json','"classic",','"unknown",')]:
            with self.subTest(file=file):
                self.edit(file,a,b)
                with self.assertRaises(ValueError):
                    audit(self.root)
                shutil.copyfile(ROOT/file,self.root/file)
                audit(self.root)

    def test_catalog_drift(self):
        classic=(self.root/'kb/kb-016.json').read_bytes()
        p=self.root/'products/hazelnut.json'
        obj=read(p)
        obj['price_inr']=591 if obj['price_inr']!=591 else 592
        p.write_text(json.dumps(obj),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'stale kb-017'):
            sync(self.root)
        sync(self.root,build=True)
        self.assertIn(f"₹{obj['price_inr']}",read(self.root/'kb/kb-017.json')['text'])
        self.assertEqual(classic,(self.root/'kb/kb-016.json').read_bytes())

    def test_offer(self):
        o=read(self.root/'config/offer.json') | dict(enabled=True,eligible_slugs=['classic'])
        s,e=offer_window(o)
        tick=timedelta(microseconds=1)
        self.assertEqual([active(o,'classic',t) for t in (s-tick,s,e-tick,e)],[False,True,True,False])
        self.assertTrue(active(o,'classic',s.astimezone(timezone.utc)))
        self.assertFalse(active(o,'hazelnut',s))
        for bad in (None,{},o|dict(enabled=False),o|dict(ends_at=o['starts_at']),o|dict(ends_at='2028-01-01')):
            self.assertFalse(active(bad,'classic',s))

class Accounting(unittest.TestCase):
    def setUp(self):
        self.m=dict(input_rate=2,cached_rate=1,output_rate=4,inr_per_usd=80,
                    price_source='synthetic',price_date='test',fx_source='test',fx_date='test',
                    settings={'demo':True},model_id='test',run_id='fixture',hashes=digests())
        self.q=(ROOT/'eval/questions.txt').read_text(encoding='utf-8').splitlines()
        self.g=[]
        self.rows=[]
        for i,q in enumerate(self.q,1):
            self.g.append(dict(question_id=str(i),baseline_good='1',optimized_good='1',
                               baseline_reason='',optimized_reason=''))
            for arm in ('baseline','optimized'):
                self.rows.append(dict(question_id=i,question=q,arm=arm,answer='synthetic',error=None,
                    elapsed_s=0.2,provider_calls=1,input_tokens=100,output_tokens=10,cached_input_tokens=20,
                    route='provider',model_id='test',run_id='fixture'))
        self.rows[1].update(provider_calls=0,model_id=None,input_tokens=0,cached_input_tokens=0,output_tokens=0,
                            route='tracking',elapsed_s=0.001)

    def test_cost_and_report(self):
        self.assertEqual(usd(self.rows[0],self.m),Decimal('0.000220'))
        self.g[0].update(optimized_good='0',optimized_reason='fixture')
        self.g[1].update(baseline_good='0',baseline_reason='fixture')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'manifest.json').write_text(json.dumps(self.m),encoding='utf-8')
            (p/'records.jsonl').write_text('\n'.join(map(json.dumps,self.rows)),encoding='utf-8')
            with (p/'grades.csv').open('w',encoding='utf-8',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(self.g[0]))
                writer.writeheader()
                writer.writerows(self.g)
            output=report(p)
        for expected in ['17.6000','16.4267','93.33','Regressed IDs = [1]','Improved IDs = [2]','0.1867']:
            self.assertIn(expected,output)

    def test_reject_bad_rows(self):
        for change in [dict(error='timeout'),dict(cached_input_tokens=101),dict(input_tokens=None),
                       dict(provider_calls=0),dict(model_id='other'),dict(question_id=2),dict(answer='')]:
            with self.subTest(change=change),self.assertRaises(ValueError):
                summarize([self.rows[0]|change]+self.rows[1:],self.g,self.m,self.q)
        for grade in ('','0'):
            self.g[0]['optimized_good']=grade
            with self.assertRaises(ValueError):
                summarize(self.rows,self.g,self.m,self.q)

if __name__=='__main__':
    unittest.main()
