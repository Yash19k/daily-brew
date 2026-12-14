"""Daily Brew storefront: one Jinja template, two JSON products, one config-driven offer.

Run: python -X utf8 app.py   (then open http://127.0.0.1:5000/)
Fixture clock for offer demos: set DAILY_BREW_NOW to an ISO time with an offset; the page labels it.
"""
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, abort, redirect, render_template, url_for

import catalog

ROOT = Path(__file__).resolve().parent
log = logging.getLogger('daily_brew.storefront')


def money(amount):
    """Format rupees: whole numbers without decimals, otherwise two places."""
    return f'₹{amount:,.0f}' if amount == int(amount) else f'₹{amount:,.2f}'


def pricing(p):
    """Server-side price arithmetic, so the page and the tests share one source."""
    price, mrp, count = p['price_inr'], p['mrp_inr'], p['pack_count']
    saving = mrp - price
    return dict(price=money(price), mrp=money(mrp), unit=money(price / count),
                saving=money(saving), saving_percent=round(saving * 100 / mrp))


def load_offer(path):
    """Return a validated offer dict, or None (with a warning) if missing or malformed."""
    try:
        offer = json.loads(Path(path).read_text(encoding='utf-8'))
        catalog.offer_window(offer)
        return offer
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        log.warning('Offer hidden: config %s is missing or invalid (%s)', path, error)
        return None


def ends_label(end):
    """Last valid minute of an exclusive end time, in the end time's own offset."""
    last = end - timedelta(minutes=1)
    offset = end.utcoffset()
    zone = 'IST' if offset == timedelta(hours=5, minutes=30) else last.strftime('UTC%z')
    return f"{last.day} {last.strftime('%b %Y')}, {last.strftime('%I:%M %p').lstrip('0').lower()} {zone}"


def offer_view(offer, slug, now):
    """Banner data for an eligible campaign that has not ended; 'active' says if it shows now.

    The banner is rendered (hidden) before its start so the client timer can reveal it.
    """
    if not offer or not offer['enabled'] or slug not in offer['eligible_slugs']:
        return None
    start, end = catalog.offer_window(offer)
    if now >= end:
        return None
    ms = lambda moment: int(moment.timestamp() * 1000)
    return dict(code=offer['code'], percent=offer['discount_percent'],
                active=catalog.active(offer, slug, now), ends=ends_label(end),
                start_ms=ms(start), end_ms=ms(end), now_ms=ms(now))


def create_app(root=ROOT, offer_path=None, clock=None):
    app = Flask(__name__, root_path=str(ROOT))
    offer_path = Path(offer_path or os.environ.get('DAILY_BREW_OFFER') or root / 'config/offer.json')
    fixture = None if clock else os.environ.get('DAILY_BREW_NOW')
    if fixture:  # labelled demo clock that keeps ticking from the given instant
        fixed, started = datetime.fromisoformat(fixture), datetime.now(timezone.utc)
        clock = lambda: fixed + (datetime.now(timezone.utc) - started)
    now_fn = clock or (lambda: datetime.now(timezone.utc))

    @app.get('/')
    def home():
        return redirect(url_for('product', slug='classic'))

    @app.get('/products/<slug>')
    def product(slug):
        products = catalog.products(root)
        if slug not in products:
            abort(404)
        p = products[slug]
        return render_template(
            'product.html', p=p, price=pricing(p), products=products.values(),
            offer=offer_view(load_offer(offer_path), slug, now_fn()),
            fixture=fixture)

    @app.errorhandler(404)
    def not_found(_):
        return ('<!doctype html><title>Not found | Daily Brew</title>'
                '<p>That product does not exist. <a href="/products/classic">See Classic Cold Brew</a>.</p>', 404)

    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    create_app().run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)))
