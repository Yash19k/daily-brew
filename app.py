"""Daily Brew storefront: one Jinja template, two JSON products, one config-driven offer.

Run: python -X utf8 app.py   (then open http://127.0.0.1:5000/)
Fixture clock for offer demos: set DAILY_BREW_NOW to an ISO time with an offset; the page labels it.
Optional chat widget (ADR-056): off unless CHAT_ENABLED=yes in .env or the environment. The browser posts
only the question to /api/chat; brew.answer() runs here, so the API key never reaches the page.
Brand film (ADR-059): when the 60-second film is in static/film/, the page shows it. Flask's static
route serves it with Range support, so the browser streams and seeks.
"""
import json
import logging
import os
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

import catalog
import provider

ROOT = Path(__file__).resolve().parent
log = logging.getLogger('daily_brew.storefront')

CHAT_MAX_CHARS = 500   # the same limit routing.validate applies
CHAT_MAX_BODY = 4096   # bytes: a 500-character question in JSON fits with room to spare
CHAT_LIMIT, CHAT_WINDOW_S = 5, 60  # questions per client IP per minute
BUSY = 'The assistant is busy, please try again in a minute.'
OFF = ("AI answers aren't available on this demo right now. "
       'Questions about your order or your health still get a local answer.')
SLOW_DOWN = "You're asking quickly. Please wait a minute, then try again."
EMPTY = 'Please type a question.'
TOO_LONG = f'Please keep your question to {CHAT_MAX_CHARS} characters or fewer.'
JSON_ONLY = 'This address only accepts questions sent from the Daily Brew page.'
FILM = 'film/Daily-Brew-Extended-60s.mp4'  # inside static/ (ADR-059)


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
    """Banner data for an enabled campaign that has not ended, or None.

    'active' is the server's verdict for this page's product. The banner is rendered (hidden)
    before its start so the client timer can reveal it; 'eligible' lets the page hide it when
    the visitor switches to a flavour the campaign does not cover.
    """
    if not offer or not offer['enabled']:
        return None
    start, end = catalog.offer_window(offer)
    if now >= end:
        return None
    ms = lambda moment: int(moment.timestamp() * 1000)
    return dict(code=offer['code'], percent=offer['discount_percent'], eligible=offer['eligible_slugs'],
                active=catalog.active(offer, slug, now), ends=ends_label(end),
                start_ms=ms(start), end_ms=ms(end), now_ms=ms(now))


def film_mb(path):
    """The brand film's size in whole MB (at least 1) for the page's labels, or None when it is absent.
    The film is stored with Git LFS; a download without LFS gets a small pointer file, which counts as absent."""
    if not path.is_file():
        return None
    with path.open('rb') as f:
        if f.read(24) == b'version https://git-lfs.':
            return None
    return max(1, round(path.stat().st_size / 1e6))


def page_product(p):
    """The validated product JSON in the shape the storefront script renders."""
    return dict(id=p['slug'], flavour=p['flavour'], name=p['name'], description=p['description'],
                price=p['price_inr'], mrp=p['mrp_inr'], savings=p['mrp_inr'] - p['price_inr'],
                perBottle=pricing(p)['unit'].lstrip('₹'), packSize=p['pack_count'], volumeMl=p['unit_ml'],
                notes=p['tasting_notes'], benefits=p['benefits'], ingredients=p['ingredients'],
                ingredientNotes=p['ingredient_notes'], steps=p['serving_steps'], faqs=p['faqs'],
                reviews=[dict(quote=r['text'], name=r['name'], city=r['city']) for r in p['reviews']],
                reviewsLabel=p['reviews_label'])


def chat_enabled(values=None):
    """True only for CHAT_ENABLED=yes (environment first, then .env). Anything else leaves the widget off."""
    values = provider.env_values() if values is None else values
    return str(values.get('CHAT_ENABLED', '')).strip().lower() == 'yes'


class RateLimit:
    """At most `limit` requests per `window` seconds per client, in memory. Resets when the server restarts."""

    def __init__(self, limit=CHAT_LIMIT, window=CHAT_WINDOW_S, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self.hits, self.lock = {}, threading.Lock()

    def allow(self, client):
        now = self.clock()
        with self.lock:
            for idle in [k for k, times in self.hits.items() if times[-1] <= now - self.window]:
                del self.hits[idle]  # forget quiet clients, so memory stays small
            times = self.hits.setdefault(client, deque())
            while times and times[0] <= now - self.window:
                times.popleft()
            if len(times) >= self.limit:
                return False
            times.append(now)
            return True


def same_origin(req):
    """True when the browser says the request came from this site's own page (Origin, else Referer)."""
    if req.headers.get('Sec-Fetch-Site', 'same-origin') != 'same-origin':
        return False
    source = urlsplit(req.headers.get('Origin') or req.headers.get('Referer') or '')
    return (source.scheme, source.netloc.lower()) == (req.scheme, req.host.lower())


def chat_reply(status, **body):
    response = jsonify(body)
    response.status_code = status
    response.headers.update({'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})
    return response


def register_chat(app, clock=time.monotonic):
    """Add POST /api/chat. Called only when the widget is on, so the default app has no such route."""
    import brew  # imported here, so the default storefront does not load the assistant at all
    from tools import smoke

    limiter, one_at_a_time = RateLimit(clock=clock), threading.Lock()

    def unavailable(message, decided, error):
        """A fixed message, never the exception text. A tracking handoff, which is local, is kept."""
        answer = '\n\n'.join(part for part in (decided.get('reply'), message) if part)
        return chat_reply(503, answer=answer, route=decided.get('route'), provider_calls=len(provider.CALLS),
                          input_tokens=None, output_tokens=None, error=error)

    def answer(question):
        with one_at_a_time:  # one question at a time, so provider.CALLS describes only this one
            provider.CALLS.clear()  # as evaluate.py does: an answer never inherits an earlier call's record
            decided = {}
            try:
                decided = brew.plan(question)  # offline: tells whether a model call would be needed
                # The ₹0 rule (ADR-045, ADR-054): a model call only on Gemini's free tier with the owner's
                # no-billing statement. Otherwise model routes get the "not available" message and no request.
                if decided['route'] not in brew.LOCAL_ROUTES and not smoke.free_tier(provider.env_values()):
                    return unavailable(OFF, decided, 'off')
                row = brew.answer(question)
            except provider.MissingCredentials:
                log.warning('Chat: AI answer unavailable (MissingCredentials)')
                return unavailable(OFF, decided, 'off')
            except Exception as exc:  # timeouts, HTTP 429/503, empty answers: logged by class and status only
                recorded = provider.CALLS[-1]['error'] if provider.CALLS else None
                log.warning('Chat: AI answer unavailable (%s)', recorded or type(exc).__name__)
                return unavailable(BUSY, decided, 'busy')
        return chat_reply(200, **{k: row[k] for k in
                                  ('answer', 'route', 'provider_calls', 'input_tokens', 'output_tokens')})

    @app.post('/api/chat')
    def chat():
        # Questions are never logged or stored. Only the client address and request times are kept, for the limit.
        if request.mimetype != 'application/json':
            return chat_reply(415, error=JSON_ONLY)
        if not same_origin(request):
            return chat_reply(403, error=JSON_ONLY)
        if (request.content_length or 0) > CHAT_MAX_BODY:
            return chat_reply(413, error=TOO_LONG)
        if not limiter.allow(request.remote_addr or 'unknown'):
            return chat_reply(429, error=SLOW_DOWN)
        request.max_content_length = CHAT_MAX_BODY  # also caps a body sent without a length
        data = request.get_json(silent=True)
        question = data.get('question') if isinstance(data, dict) else None
        if not isinstance(question, str) or not question.strip():
            return chat_reply(400, error=EMPTY)
        if len(question) > CHAT_MAX_CHARS:
            return chat_reply(400, error=TOO_LONG)
        return answer(question)


def create_app(root=ROOT, offer_path=None, clock=None, chat=None, chat_clock=time.monotonic):
    app = Flask(__name__, root_path=str(ROOT))
    chat = chat_enabled() if chat is None else chat
    app.config['TEMPLATES_AUTO_RELOAD'] = True  # template edits show without a restart
    offer_path = Path(offer_path or os.environ.get('DAILY_BREW_OFFER') or root / 'config/offer.json')
    fixture = None if clock else os.environ.get('DAILY_BREW_NOW')
    if fixture:  # labelled demo clock that keeps ticking from the given instant
        fixed, started = datetime.fromisoformat(fixture), datetime.now(timezone.utc)
        clock = lambda: fixed + (datetime.now(timezone.utc) - started)
    now_fn = clock or (lambda: datetime.now(timezone.utc))
    film = root / 'static' / FILM

    @app.get('/')
    def home():
        return redirect(url_for('product', slug='classic'))

    @app.get('/products/<slug>')
    def product(slug):
        products = catalog.products(root)
        if slug not in products:
            abort(404)
        p = products[slug]
        offer = offer_view(load_offer(offer_path), slug, now_fn())
        data = dict(slug=slug, offer=offer, products=[page_product(x) for x in products.values()],
                    titles={x['slug']: f"{x['name']} | Daily Brew" for x in products.values()})
        return render_template('product.html', p=p, price=pricing(p), products=products.values(),
                               offer=offer, data=data, fixture=fixture, chat=chat, film=film_mb(film), film_path=FILM)

    @app.errorhandler(404)
    def not_found(_):
        return ('<!doctype html><title>Not found | Daily Brew</title>'
                '<p>That product does not exist. <a href="/products/classic">See Classic Cold Brew</a>.</p>', 404)

    if chat:
        register_chat(app, chat_clock)
        log.info('Chat widget on (CHAT_ENABLED=yes): POST /api/chat')
    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    create_app().run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)))
