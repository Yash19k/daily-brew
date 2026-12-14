"""Offline catalog projection. Run from the repo root with --build or --check."""
import argparse
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
SLOTS = {'classic': 'kb-016', 'hazelnut': 'kb-017'}

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def require(condition, message):
    if not condition:
        raise ValueError(message)

def products(root=ROOT):
    result = {}
    for slug in SLOTS:
        p = read(root/'products'/f'{slug}.json')
        require(p['slug'] == slug and p['flavour'].lower() == slug, 'identity')
        for key in ('unit_ml','pack_count','price_inr','mrp_inr'):
            require(type(p[key]) is int and p[key] > 0, key)
        size, count = p['unit_ml'], p['pack_count']
        require(p['name'] == f"Daily Brew {p['flavour']} Cold Brew, {size} ml × {count} pack", 'title')
        require(p['price_inr'] <= p['mrp_inr'], 'price')
        if slug == 'classic':
            require((size, count, p['price_inr'], p['mrp_inr']) == (200,6,540,600), 'Classic contract')
        for key in ('benefits','ingredients','serving_steps'):
            require(isinstance(p[key],list) and p[key] and all(isinstance(x,str) and x.strip() for x in p[key]), key)
        require(len(p['benefits']) == 3 and len(p['faqs']) == 4, 'section counts')
        require(all(f['question'].strip() and f['answer'].strip() for f in p['faqs']), 'FAQ')
        answers = ' '.join(f['answer'] for f in p['faqs'])
        # Explicit copy checks for this two-product fixture, not a general natural-language validator.
        for term in (f'{size} ml', f'{size*count/1000:g} litres','2–6°C','7 days','150 mg'):
            require(term in answers, f'{slug} FAQ needs {term}')
        require(p['reviews'] and p['reviews_label'].strip() and all(
            r['name'].strip() and r['text'].strip() and type(r['rating']) is int and 1<=r['rating']<=5
            for r in p['reviews']), 'reviews')
        require(p['image']['src'] == f'/static/{slug}.svg' and p['image']['alt'].strip(), 'image metadata')
        result[slug] = p
    return result

def projection(p, key):
    fact = (f"{p['name']}. Pack price ₹{p['price_inr']}, MRP ₹{p['mrp_inr']}. "
            f"Ingredients: {', '.join(p['ingredients'])}.")
    return json.dumps(dict(id=key, topic='products', text=fact), ensure_ascii=False, indent=2)+'\n'

def offer_window(offer):
    require(type(offer['enabled']) is bool, 'enabled')
    require(isinstance(offer['code'],str) and offer['code'].strip(), 'code')
    require(type(offer['discount_percent']) is int and 0 < offer['discount_percent'] <= 100, 'percent')
    eligible = offer['eligible_slugs']
    require(isinstance(eligible,list) and eligible and set(eligible)<=set(SLOTS), 'eligibility')
    start,end = (datetime.fromisoformat(offer[key]) for key in ('starts_at','ends_at'))
    require(start.tzinfo and end.tzinfo and start < end, 'window')
    return start,end

def active(offer,slug,now):
    try:
        start,end = offer_window(offer)
        return offer['enabled'] and slug in offer['eligible_slugs'] and start <= now < end
    except (ValueError, TypeError, KeyError, AttributeError):
        return False

def sync(root=ROOT, build=False):
    data = products(root)
    for slug,key in SLOTS.items():
        path = root/'kb'/f'{key}.json'
        content = projection(data[slug],key)
        if build:
            path.write_text(content,encoding='utf-8',newline='\n')
        require(path.read_text(encoding='utf-8') == content, f'stale {key} - run catalog.py --build')
    expected = {f'kb-{i:03d}.json' for i in range(1,18)}
    require({f.name for f in (root/'kb').iterdir()} == expected, 'unexpected or missing KB files')
    for name in sorted(expected):
        entry = read(root/'kb'/name)
        require(entry['id']+'.json' == name and entry['topic'].strip() and entry['text'].strip(),name)
    return data

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check',action='store_true')
    group.add_argument('--build',action='store_true')
    args=parser.parse_args()
    sync(build=args.build)
    offer_window(read(ROOT/'config/offer.json'))
    print('OK: 2 products, 17 KB files, valid offer configuration. Artwork and UI checked separately.')
