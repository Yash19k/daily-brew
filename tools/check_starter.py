"""Guard the supplied facts, baseline logic and reviewed evaluation fixtures."""
from pathlib import Path
import ast,csv,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from catalog import sync,offer_window,read,require

def protected(src):
    tree=ast.parse(src)
    protected_parts = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == 'call_llm':
            protected_parts.append(ast.unparse(node.args))
        elif isinstance(node,(ast.FunctionDef,ast.Assign)):
            protected_parts.append(ast.get_source_segment(src,node))
    return protected_parts

def audit(root=ROOT):
    lock=read(root/'tools/fixture-lock.json')
    for path,expected in lock.items():
        actual=(root/path).read_text(encoding='utf-8')
        if path=='baseline.py':
            actual=str(protected(actual))
        require(hashlib.sha256(actual.encode()).hexdigest()==expected,f'protected input changed: {path}')
    sync(root)
    offer_window(read(root/'config/offer.json'))
    for name in ('plan','eval','ui','audit'):
        require((root/f'.claude/skills/brew-{name}/SKILL.md').is_file(),name)
    for file in ('CLAUDE.md','docs/START-HERE.md','docs/ARCHITECTURE.md','docs/MEASUREMENT.md',
                 'prompts/00-START.md','.env.example','AI_NOTES.md'):
        require((root/file).read_text(encoding='utf-8').strip(),file)
    with (root/'eval/grades.csv').open(encoding='utf-8',newline='') as f:
        grades=list(csv.DictReader(f))
    require([g['question_id'] for g in grades]==list(map(str,range(1,16))), 'grade IDs')
    require(all(not g[k] for g in grades for k in g if k!='question_id'),'keep the template blank')

if __name__=='__main__':
    audit()
    print('PASS: protected baseline functions and prompt, 5 seeds, 17 KB files, products, offer, frozen eval inputs and kit files.')
    print('No UI or live model checked.')
