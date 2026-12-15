"""Offline storefront tests (Part A). Skipped when Flask is not installed."""
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path

import catalog

try:
    import app as storefront
except ImportError:  # Flask is optional for the Part B suite
    storefront = None

ROOT = Path(__file__).resolve().parents[1]
LIVE = datetime.fromisoformat('2026-12-14T12:00:00+05:30')


def page(slug='classic', now=LIVE, offer_path=None, root=ROOT):
    client = storefront.create_app(root=root, offer_path=offer_path, clock=lambda: now).test_client()
    response = client.get(f'/products/{slug}')
    return response.status_code, response.get_data(as_text=True)


def payload(html):
    """The data the page script renders from (the template's #brew-data JSON)."""
    match = re.search(r'<script type="application/json" id="brew-data">(.*?)</script>', html, re.S)
    return json.loads(match.group(1))


def item(html, slug):
    return next(x for x in payload(html)['products'] if x['id'] == slug)


def banner(html):
    """'shown', 'hidden' (rendered for the client timer) or None (not rendered)."""
    offer = payload(html)['offer']
    return None if offer is None else ('shown' if offer['active'] else 'hidden')


@unittest.skipIf(storefront is None, 'Flask not installed')
class Routes(unittest.TestCase):
    def test_home_redirects_to_classic_and_unknown_is_404(self):
        client = storefront.create_app(clock=lambda: LIVE).test_client()
        self.assertTrue(client.get('/').headers['Location'].endswith('/products/classic'))
        self.assertEqual(client.get('/products/espresso').status_code, 404)

    def test_both_products_render_from_one_template(self):
        for slug, p in catalog.products().items():
            status, html = page(slug)
            self.assertEqual(status, 200)
            self.assertIn(f'<title>{p["name"]} | Daily Brew</title>', html)
            self.assertIn(f'data-flavour="{slug}"', html)
            self.assertIn('/static/dist/app.js', html)
            data = payload(html)
            self.assertEqual(data['slug'], slug)
            self.assertEqual([x['id'] for x in data['products']], ['classic', 'hazelnut'])
            self.assertEqual(item(html, slug), storefront.page_product(p))

    def test_built_assets_exist_and_match_the_sources(self):
        for name in ('app.js', 'app.css', 'sun.svg'):
            self.assertTrue((ROOT / 'static/dist' / name).is_file(), f'run npm run build in frontend/ ({name})')
        # Mirrors sourceHash() in frontend/vite.config.js: a stale bundle fails here.
        front = ROOT / 'frontend'
        files = ['package-lock.json', 'vite.config.js'] + [
            p.relative_to(front).as_posix() for d in ('src', 'public') for p in (front / d).rglob('*') if p.is_file()]
        digest = hashlib.sha256()
        for path in sorted(files):
            digest.update((path + '\n' + (front / path).read_text(encoding='utf-8').replace('\r', '') + '\n').encode())
        stamp = json.loads((ROOT / 'static/dist/build-stamp.json').read_text(encoding='utf-8'))
        self.assertEqual(stamp['sources'], digest.hexdigest(), 'frontend/ changed: run npm run build and commit static/dist/')


@unittest.skipIf(storefront is None, 'Flask not installed')
class Content(unittest.TestCase):
    def test_prices_unit_prices_and_savings(self):
        expected = {'classic': (540, 600, 60, '90', '₹540', '₹600', '₹90', '₹60'),
                    'hazelnut': (594, 660, 66, '99', '₹594', '₹660', '₹99', '₹66')}
        for slug, (price, mrp, saving, unit, *shown) in expected.items():
            html = page(slug)[1]
            x = item(html, slug)
            self.assertEqual((x['price'], x['mrp'], x['savings'], x['perBottle']), (price, mrp, saving, unit))
            for value in shown:  # the no-script fallback shows the same numbers
                self.assertIn(value, html.split('<article class="noscript">')[1])

    def test_required_sections(self):
        for slug, p in catalog.products().items():
            x = item(page(slug)[1], slug)
            self.assertEqual(len(x['benefits']), 3)
            self.assertEqual(len(x['faqs']), 4)
            self.assertEqual(x['ingredients'], p['ingredients'])
            self.assertEqual(len(x['ingredientNotes']), len(p['ingredients']))
            self.assertEqual(len(x['steps']), len(p['serving_steps']))
            self.assertTrue(x['reviews'] and all(r['quote'] and r['name'] and r['city'] for r in x['reviews']))
            self.assertEqual(x['reviewsLabel'], p['reviews_label'])

    def test_product_text_is_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_data(Path(tmp))
            path = root / 'products/classic.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            data['description'] = '<script>alert(1)</script>'
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            html = page(root=root)[1]
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', html)  # meta description and fallback
        self.assertEqual(item(html, 'classic')['description'], '<script>alert(1)</script>')  # JSON-escaped, decoded intact


@unittest.skipIf(storefront is None, 'Flask not installed')
class Offer(unittest.TestCase):
    """The CONTENT.md offer oracle, observed in the rendered page."""

    def test_oracle_instants(self):
        cases = [('2026-11-30T23:59:59+05:30', 'hidden'), ('2026-12-01T00:00:00+05:30', 'shown'),
                 ('2026-11-30T18:30:00+00:00', 'shown'),  # UTC equivalent of the start
                 ('2026-12-31T23:59:59+05:30', 'shown'), ('2027-01-01T00:00:00+05:30', None),
                 ('2026-12-31T18:29:59+00:00', 'shown')]
        for instant, state in cases:
            with self.subTest(instant=instant):
                self.assertEqual(banner(page(now=datetime.fromisoformat(instant))[1]), state)

    def test_client_timer_gets_the_window(self):
        html = page()[1]
        start = int(datetime.fromisoformat('2026-12-01T00:00:00+05:30').timestamp() * 1000)
        end = int(datetime.fromisoformat('2027-01-01T00:00:00+05:30').timestamp() * 1000)
        offer = payload(html)['offer']
        self.assertEqual((offer['start_ms'], offer['end_ms'], offer['code'], offer['percent']), (start, end, 'BREW15', 15))
        self.assertEqual(offer['ends'], '31 Dec 2026, 11:59 pm IST')

    def test_bad_configs_hide_the_offer_but_keep_the_product(self):
        good = json.loads((ROOT / 'config/offer.json').read_text(encoding='utf-8'))
        variants = {
            'disabled': {**good, 'enabled': False},
            'missing dates': {k: v for k, v in good.items() if k != 'ends_at'},
            'invalid order': {**good, 'starts_at': good['ends_at'], 'ends_at': good['starts_at']},
            'malformed': '{not json',
            'missing file': None,
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, config in variants.items():
                path = Path(tmp) / f'{name}.json'
                if config is not None:
                    path.write_text(config if isinstance(config, str) else json.dumps(config), encoding='utf-8')
                with self.subTest(name), self.assertLogs('daily_brew.storefront', 'WARNING') if name in (
                        'missing dates', 'invalid order', 'malformed', 'missing file') else nullcontext():
                    status, html = page('classic', offer_path=path)
                    self.assertEqual(status, 200)
                    self.assertIsNone(banner(html))
                    self.assertIn('₹540', html)

    def test_ineligible_product_gets_a_hidden_banner_it_cannot_show(self):
        good = json.loads((ROOT / 'config/offer.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'offer.json'
            path.write_text(json.dumps({**good, 'eligible_slugs': ['hazelnut']}), encoding='utf-8')
            classic, hazelnut = (payload(page(slug, offer_path=path)[1])['offer'] for slug in ('classic', 'hazelnut'))
        self.assertFalse(classic['active'])
        self.assertTrue(hazelnut['active'])
        self.assertEqual(classic['eligible'], ['hazelnut'])  # the page hides it again on switching to Classic


@unittest.skipIf(storefront is None, 'Flask not installed')
class Consistency(unittest.TestCase):
    def test_page_matches_kb_projection(self):
        for slug, key in catalog.SLOTS.items():
            p = catalog.products()[slug]
            kb = json.loads((ROOT / f'kb/{key}.json').read_text(encoding='utf-8'))['text']
            html = page(slug)[1]
            x = item(html, slug)
            for value in (x['name'], f"₹{x['price']}", f"₹{x['mrp']}", ', '.join(x['ingredients'])):
                self.assertIn(value, kb)
            self.assertIn(f'<h1>{p["name"]}</h1>', html)
        kb001 = json.loads((ROOT / 'kb/kb-001.json').read_text(encoding='utf-8'))['text']
        kb005 = json.loads((ROOT / 'kb/kb-005.json').read_text(encoding='utf-8'))['text']
        for term in ('2–6°C', '7 days'):
            self.assertIn(term, kb001)
        self.assertIn('150 mg', kb005)

    def test_price_change_flows_to_page_and_kb_only_for_that_product(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_data(Path(tmp))
            before = {slug: item(page(slug, root=root)[1], slug) for slug in catalog.SLOTS}
            kb_before = {k: (root / f'kb/{k}.json').read_text(encoding='utf-8') for k in catalog.SLOTS.values()}
            path = root / 'products/hazelnut.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            data['price_inr'] = 600
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'stale kb-017'):
                catalog.sync(root)
            catalog.sync(root, build=True)
            after = {slug: item(page(slug, root=root)[1], slug) for slug in catalog.SLOTS}
            self.assertEqual(before['classic'], after['classic'])
            self.assertEqual((after['hazelnut']['price'], after['hazelnut']['perBottle']), (600, '100'))
            self.assertIn('₹600', page('hazelnut', root=root)[1].split('<article class="noscript">')[1])
            self.assertEqual(kb_before['kb-016'], (root / 'kb/kb-016.json').read_text(encoding='utf-8'))
            self.assertIn('Pack price ₹600', (root / 'kb/kb-017.json').read_text(encoding='utf-8'))


@unittest.skipIf(storefront is None, 'Flask not installed')
class Film(unittest.TestCase):
    """The brand film section (ADR-059), tested with a small stand-in file, never the real render."""
    VIDEO = bytes(range(256)) * 8  # 2 KB stand-in
    URL = '/static/' + (storefront.FILM if storefront else '')

    def root_with_film(self, tmp):
        root = copy_data(Path(tmp))
        path = root / 'static' / storefront.FILM
        path.parent.mkdir(parents=True)
        path.write_bytes(self.VIDEO)
        return root

    def test_section_sits_between_pour_and_reviews_and_loads_nothing_until_play(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = page(root=self.root_with_film(tmp))[1]
        main = html.split('</main>')[0]
        self.assertLess(main.index('id="pour"'), main.index('id="film"'))
        self.assertLess(main.index('id="film"'), main.index('id="reviews"'))
        video = re.search(r'<video[^>]*>', main).group(0)
        self.assertIn('preload="none"', video)
        self.assertIn('controls', video)
        self.assertNotIn('autoplay', video)
        self.assertIn('/static/film/poster.jpg', video)
        self.assertTrue((ROOT / 'static/film/poster.jpg').is_file())
        self.assertIn(f'src="{self.URL}"', main)
        self.assertIn(self.URL, html.split('<article class="noscript">')[1])

    def test_static_route_answers_range_requests(self):
        # The film is served by Flask's static route; the poster beside it takes the same path.
        client = storefront.create_app(clock=lambda: LIVE).test_client()
        poster = (ROOT / 'static/film/poster.jpg').read_bytes()
        part = client.get('/static/film/poster.jpg', headers={'Range': 'bytes=100-199'})
        self.assertEqual((part.status_code, part.data), (206, poster[100:200]))
        part.close()

    def test_git_lfs_pointer_counts_as_no_film(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.root_with_film(tmp)
            (root / 'static' / storefront.FILM).write_text(
                'version https://git-lfs.github.com/spec/v1\noid sha256:' + '0' * 64 + '\nsize 137248416\n', encoding='utf-8')
            html = page(root=root)[1]
        self.assertNotIn('id="film"', html)

    def test_no_file_means_no_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = page(root=copy_data(Path(tmp)))[1]
        self.assertNotIn('id="film"', html)
        self.assertNotIn(self.URL, html)


def copy_data(root):
    for folder in ('products', 'kb', 'config'):
        shutil.copytree(ROOT / folder, root / folder)
    return root


if __name__ == '__main__':
    unittest.main()
