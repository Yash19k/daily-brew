"""Offline storefront tests (Part A). Skipped when Flask is not installed."""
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

ROOT = Path(__file__).resolve().parent
LIVE = datetime.fromisoformat('2026-12-14T12:00:00+05:30')


def page(slug='classic', now=LIVE, offer_path=None, root=ROOT):
    client = storefront.create_app(root=root, offer_path=offer_path, clock=lambda: now).test_client()
    response = client.get(f'/products/{slug}')
    return response.status_code, response.get_data(as_text=True)


def banner(html):
    """'shown', 'hidden' (rendered for the client timer) or None (not rendered)."""
    match = re.search(r'<aside class="offer"[^>]*>', html)
    return None if not match else ('hidden' if ' hidden' in match.group(0) else 'shown')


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
            self.assertIn(f'src="{p["image"]["src"]}" alt="{p["image"]["alt"]}"', html)
            self.assertTrue((ROOT / p['image']['src'].lstrip('/')).is_file())


@unittest.skipIf(storefront is None, 'Flask not installed')
class Content(unittest.TestCase):
    def test_prices_unit_prices_and_savings(self):
        expected = {'classic': ('₹540', '₹600', '₹90 per bottle', 'You save ₹60 (10%)'),
                    'hazelnut': ('₹594', '₹660', '₹99 per bottle', 'You save ₹66 (10%)')}
        for slug, values in expected.items():
            html = page(slug)[1]
            for value in values:
                self.assertIn(value, html, f'{slug}: {value}')
            self.assertIn(f'<s><span class="vh">was </span>{values[1]}</s>', html)

    def test_required_sections(self):
        for slug, p in catalog.products().items():
            html = page(slug)[1]
            self.assertEqual(len(re.findall(r'<details>', html)), 4)
            for faq in p['faqs']:
                self.assertIn(f'<summary>{faq["question"]}</summary>', html)
            for item in p['benefits'] + p['ingredients'] + p['serving_steps']:
                self.assertIn(f'<li>{item}</li>', html)
            self.assertIn('id="serve"', html)
            self.assertIn('href="#serve"', html)
            self.assertIn(p['reviews_label'], html)
            for review in p['reviews']:
                self.assertIn(review['text'], html)
                self.assertIn(f'Rated {review["rating"]} out of 5', html)

    def test_product_text_is_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_data(Path(tmp))
            path = root / 'products/classic.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            data['description'] = '<script>alert(1)</script>'
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            html = page(root=root)[1]
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', html)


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
        self.assertIn(f'data-start="{start}" data-end="{end}"', html)
        self.assertIn('Ends 31 Dec 2026, 11:59 pm IST', html)

    def test_bad_configs_hide_the_offer_but_keep_the_product(self):
        good = json.loads((ROOT / 'config/offer.json').read_text(encoding='utf-8'))
        variants = {
            'disabled': {**good, 'enabled': False},
            'ineligible': {**good, 'eligible_slugs': ['hazelnut']},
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


@unittest.skipIf(storefront is None, 'Flask not installed')
class Consistency(unittest.TestCase):
    def test_page_matches_kb_projection(self):
        for slug, key in catalog.SLOTS.items():
            p = catalog.products()[slug]
            kb = json.loads((ROOT / f'kb/{key}.json').read_text(encoding='utf-8'))['text']
            html = page(slug)[1]
            for value in (p['name'], f"₹{p['price_inr']}", f"₹{p['mrp_inr']}", ', '.join(p['ingredients'])):
                self.assertIn(value, kb)
            for value in (f"₹{p['price_inr']}", f"₹{p['mrp_inr']}", *p['ingredients']):
                self.assertIn(value, html)
        kb001 = json.loads((ROOT / 'kb/kb-001.json').read_text(encoding='utf-8'))['text']
        kb005 = json.loads((ROOT / 'kb/kb-005.json').read_text(encoding='utf-8'))['text']
        for term in ('2–6°C', '7 days'):
            self.assertIn(term, kb001)
        self.assertIn('150 mg', kb005)

    def test_price_change_flows_to_page_and_kb_only_for_that_product(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_data(Path(tmp))
            before = {slug: page(slug, root=root)[1] for slug in catalog.SLOTS}
            kb_before = {k: (root / f'kb/{k}.json').read_text(encoding='utf-8') for k in catalog.SLOTS.values()}
            path = root / 'products/hazelnut.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            data['price_inr'] = 600
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'stale kb-017'):
                catalog.sync(root)
            catalog.sync(root, build=True)
            after = {slug: page(slug, root=root)[1] for slug in catalog.SLOTS}
            self.assertEqual(before['classic'], after['classic'])
            self.assertIn('₹600', after['hazelnut'])
            self.assertIn('₹100 per bottle', after['hazelnut'])
            self.assertEqual(kb_before['kb-016'], (root / 'kb/kb-016.json').read_text(encoding='utf-8'))
            self.assertIn('Pack price ₹600', (root / 'kb/kb-017.json').read_text(encoding='utf-8'))


def copy_data(root):
    for folder in ('products', 'kb', 'config'):
        shutil.copytree(ROOT / folder, root / folder)
    return root


if __name__ == '__main__':
    unittest.main()
