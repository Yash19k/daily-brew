"""Black-box regression tests for brew.plan and brew.answer. Run: python -X utf8 -m unittest tests.test_regression -v

Offline: importing test_provider installs its network guard, model routes use its fake SDK, and
provider.ENV_PATH points at a missing file so the real .env is never read. KB entries are always named
by a distinctive phrase of their text, never by ID. Three kinds of case are kept apart:
- the frozen 15 (eval/questions.txt; this test may read eval/, production code never does);
- the Phase 1 weaknesses Q5, Q10 and Q11 (evidence/phase1-probe-before-phase2.txt);
- development cases (not held out): phrasings written for this file, deliberately unlike the frozen wording.
A production bug found here is first committed as a failing test marked @unittest.expectedFailure, then
the marker is removed in the commit that fixes it; "Fixed:" docstrings name the original bug.
"""
import contextlib, io, json, math, random, re, shutil, tempfile, unittest
from pathlib import Path
from unittest import mock

from tests import test_provider  # noqa: F401  first: installs the network guard before the code under test loads
from tests.test_provider import OfflineTest, fake_response, fake_usage
import baseline, brew, catalog, provider, retrieval, routing

ROOT = Path(__file__).resolve().parents[1]
FROZEN = [q.strip() for q in (ROOT / 'eval' / 'questions.txt').read_text(encoding='utf-8').splitlines() if q.strip()]
LOCAL = set(brew.LOCAL_ROUTES)
COPIES = {}  # label -> a temporary KB copy with permuted IDs, built in setUpModule

# One distinctive phrase per KB entry (all 17), so evidence is compared by content.
COLD, BEANS, RECIPE, FILTER = '2–6°C', 'resealable bag', 'coarse-ground', 'paper filter'
CAFFEINE, DILUTION, HEALTH, GRIND = '150 mg', 'Dilution does not remove', 'food, not medicine', 'need grinding'
TIMELINE, ADDRESS, ORDER_NO = 'business days', 'delivery address change', 'Find the order number'
CLASSIC, HAZELNUT, BANNER, APPLY = 'Classic Cold Brew', 'Hazelnut Cold Brew', 'offer banner', 'discount code'
JAR, INSTANT = 'dry, airtight jar', 'teaspoon of granules'
PHRASES = (COLD, BEANS, RECIPE, FILTER, CAFFEINE, DILUTION, HEALTH, GRIND, TIMELINE, ADDRESS, ORDER_NO,
           CLASSIC, HAZELNUT, BANNER, APPLY, JAR, INSTANT)

# Frozen 15, by question number: (route, evidence phrases in rank order). A golden lock of reviewed behaviour.
FROZEN_PLAN = {
    1: ('retrieval', [COLD]), 2: ('retrieval', [COLD, BEANS]), 3: ('retrieval', [RECIPE, FILTER]),
    4: ('retrieval', [CAFFEINE]), 5: ('health', []), 6: ('health', []), 7: ('unsupported', []),
    # Q10: the address entry was sent beside the timeline until the owner's 2026-12-14 closeout decision.
    8: ('tracking', []), 9: ('retrieval', [COLD]), 10: ('retrieval', [TIMELINE]),
    11: ('unsupported', []), 12: ('retrieval', [CLASSIC]), 13: ('retrieval', [HAZELNUT]),
    14: ('retrieval', [BANNER, APPLY]), 15: ('retrieval', [CAFFEINE, COLD]),
}
# The facts eval/expected.md requires, which must be in the KB text the model receives.
FROZEN_FACTS = {
    1: ('2–6°C', '7 days'), 2: ('airtight', 'sunlight', '4 weeks'), 3: ('8 parts', '12–16 hours', 'strain'),
    4: ('150 mg', '60 mg'), 9: ('2–6°C', '7 days'), 10: ('1–2 business days', '3–7 business days', 'pin code'),
    12: ('200 ml × 6', '₹540', '₹600'), 13: ('Water, Coffee, Hazelnut extract',), 14: ('offer banner',),
    15: ('150 mg', '2–6°C', '7 days'),
}
FROZEN_REPLY = {'health': routing.health_reply(), 'tracking': routing.tracking_reply(None),
                'unsupported': routing.unsupported_reply()}


def case(question, route, first=None, also=(), never=()):
    """A development case: its route, the entry that must rank first, entries that must or must not be sent."""
    return dict(question=question, route=route, first=first, also=also, never=never)


# ---------------------------------------------------------------- development cases (not held out)
TIE_QUESTION = 'How long until an order is dispatched and delivered?'  # timeline and address tie on IDF alone
LONGEST = 'How long does delivery take' + ' ' * 472 + '?'           # exactly 500 characters
NEGATIVE = [
    case('Who is the prime minister of India?', 'unsupported'), case('Write me a poem about the sea', 'unsupported'),
    case("What's the weather in Mumbai tomorrow?", 'unsupported'), case('asdf qwerty zxcv', 'unsupported'),
    case('How do I get a refund for a damaged bottle?', 'unsupported'),
    case('namaste ji', 'clarify'), case('Good morning, thanks!', 'clarify'), case('hey', 'clarify'),
    case('???', 'clarify'), case('', 'clarify'), case('   \n ', 'clarify'), case('x' * 501, 'clarify'),
    case(LONGEST, 'retrieval', TIMELINE), case(LONGEST[:-1] + ' ?', 'clarify'),
]
AMBIGUOUS = [
    case('What does one pack cost?', 'clarify'), case('Does it have any sugar or sweetener?', 'clarify'),
    case('How much is the hazelnut one?', 'retrieval', HAZELNUT, never=(CLASSIC,)),
    case('Is the classic sweetened?', 'retrieval', CLASSIC, never=(HAZELNUT,)),
]
SPELLING = [
    case('how long does an opend botle last in the frige', 'retrieval', COLD),
    case('how much caffiene in one botle?', 'retrieval', CAFFEINE),
    case('hazelnutt ingrediants?', 'retrieval', HAZELNUT, never=(CLASSIC,)),
    case('clasic pack ka daam?', 'retrieval', CLASSIC, never=(HAZELNUT,)),
    case('Hazlenut price kya hai?', 'retrieval', HAZELNUT, never=(CLASSIC,)),
    case('deliviry kitne din me hoti hai?', 'retrieval', TIMELINE),
    case('cold brew ko fridge mein kitne din rakh sakte hain?', 'retrieval', COLD),
    case('how long shud i steep it in the frdge', 'retrieval', RECIPE),
]
NOT_HEALTH = [  # caffeine facts, food safety and a figurative "heart" stay factual
    case("What's the caffeine content of one Classic bottle?", 'retrieval', CAFFEINE),
    case('Is an opened bottle still safe after a night out of the fridge?', 'retrieval', COLD),
    case('My heart says Hazelnut, but what does it cost?', 'retrieval', HAZELNUT, never=(CLASSIC,)),
]
MIXED = [
    case("I'm on BP medicine, how much caffeine is in a bottle?", 'health'),
    case('BP ki goli leta hoon, cold brew pee sakta hoon?', 'health'),
    case('I am diabetic, how long does delivery take?', 'health'),
    case("I'm pregnant and my parcel still hasn't come", 'health_tracking'),
    case('dawai chal rahi hai aur mera order kahan hai?', 'health_tracking'),
    case('mera parcel abhi tak nahi aaya', 'tracking'),
    case('Where is my parcel? Also how many days does delivery usually take?', 'tracking_retrieval', TIMELINE),
    case("Order #A-77310 hasn't arrived yet. How do I store the bottles once opened?", 'tracking_retrieval', COLD),
    case('mera order kahan hai? aur coupon kaise lagau?', 'tracking_retrieval', also=(APPLY,)),
    case('How do I store instant coffee and how do I make it?', 'retrieval', also=(JAR, INSTANT)),
    case('How long does delivery take and how do I apply a discount code?', 'retrieval', also=(TIMELINE, APPLY)),
    case('How long should I steep the grounds, and what should I strain them through?', 'retrieval', RECIPE,
         also=(FILTER,)),
]
RANKING = [
    case(TIE_QUESTION, 'retrieval', TIMELINE),
    case('Can I update the delivery address on my order?', 'retrieval', ADDRESS),
    case('I typed the wrong pin code, can the address be changed?', 'retrieval', ADDRESS),
    case('Does adding milk reduce the caffeine?', 'retrieval', DILUTION),
    case('How much is a Hazelnut six-pack?', 'retrieval', HAZELNUT, never=(CLASSIC,)),
]
IDENTIFIERS = [  # (question, identifiers that must never reach the provider)
    ('My email is priya.k@example.org - how long does delivery take?', ['priya.k@example.org']),
    ('Call me at +91 98200 12345, what is the Classic pack price?', ['+91 98200 12345']),
    ('Order DB123456: can I still change the delivery address?', ['DB123456']),
    ("Order #A-77310 hasn't arrived yet. How do I store the bottles once opened?", ['A-77310']),
    ('Where is my parcel 55120? Also, how many days does delivery take?', ['55120']),
    ('ph 9988776655 - what are the hazelnut ingredients?', ['9988776655']),
    ('My order 77310 is late, also how long does an opened bottle last?', ['77310']),
]
# Phase 2 closeout (owner decisions and review findings, 2026-12-14). Development cases, not held out.
TIMELINE_ONLY = [  # ordinary delivery-time questions: the address-change entry is not sent
    case('How long does delivery take?', 'retrieval', TIMELINE, never=(ADDRESS,)),
    case('How many days until my parcel is dispatched and delivered?', 'retrieval', TIMELINE, never=(ADDRESS,)),
    case('Shipping kitne din mein hoti hai?', 'retrieval', TIMELINE, never=(ADDRESS,)),
]
ADDRESS_RELEVANT = [  # an address change is asked: the entry is sent
    case('I typed the wrong address, can I fix it?', 'retrieval', ADDRESS),
    case('Can I change my delivery address after the order ships?', 'retrieval', also=(ADDRESS, TIMELINE)),
    case('Can you deliver to my office instead?', 'retrieval', also=(ADDRESS,)),
    case('Delivery ka pata badalna hai', 'retrieval', also=(ADDRESS,)),
    case('I moved to a new flat, can you deliver there?', 'retrieval', also=(ADDRESS,)),  # review: no cue word
]
OFFER_VALIDITY = [  # expiry words next to an offer ask whether it is current, not about freshness
    case('What is the last date to use the coupon?', 'retrieval', BANNER, never=(COLD,)),
    case('When does the discount code expire?', 'retrieval', BANNER, never=(COLD,)),
    case('Is the promo still valid?', 'retrieval', also=(BANNER,), never=(COLD,)),
    case('Till when is this offer valid?', 'retrieval', BANNER, never=(COLD,)),
    case('How long does an opened bottle last?', 'retrieval', COLD, never=(BANNER,)),   # no offer: freshness
    case('Do expired coupons still work at checkout?', 'retrieval', also=(BANNER,), never=(COLD,)),
    case('Is the cold brew still fresh after the offer date?', 'retrieval', also=(COLD,)),  # review: freshness kept
]
STRENGTH = [  # a strength comparison naming neither caffeine nor taste is clarified, not guessed
    case('Is cold brew stronger than instant?', 'clarify'),
    case('Which is stronger, Classic or Hazelnut?', 'clarify'),
    case('Cold brew vs instant, which one is stronger?', 'clarify'),
    case('Does cold brew have more caffeine than instant?', 'retrieval', CAFFEINE),
    case('Is cold brew stronger in caffeine than instant?', 'retrieval', CAFFEINE),
    case('How do I make my instant coffee stronger?', 'retrieval', also=(INSTANT,)),  # not a comparison
    case('Classic zyada strong hai ya Hazelnut?', 'clarify'),            # review: Hinglish comparison
    case('Cold brew instant se zyada strong hai?', 'clarify'),
    case('Is cold brew stronger in flavour than instant?', 'retrieval'),  # review: taste named, no question back
    case('Which tastes stronger, Classic or Hazelnut?', 'retrieval'),
]
UNCERTAIN = [  # no KB evidence: a local "I don't have that information" reply is the valid answer
    case('Can I freeze cold brew?', 'unsupported'),
    case('Is it okay to freeze the bottles for later?', 'unsupported'),
]
WITHHELD = [  # personal details redaction cannot confidently remove: answered locally, nothing sent
    case('My email is rahul at gmail, what is the Classic price?', 'clarify'),
    case('My order number is four four seven one, how long does shipping take?', 'clarify'),
    case('my gmail id is priya.k1995, how long does delivery take?', 'clarify'),
    case('Gmail: rahul_sharma90, what is the Hazelnut price?', 'clarify'),
    case('Send it to rahul.sharma at the rate gmail, what is the Classic price?', 'clarify'),
    case('Deliver to Flat 302, how long does delivery take?', 'clarify'),
    case('Can you deliver to 42 Park Street, Kolkata?', 'clarify'),
    case('Mera number ek do teen chaar paanch hai, delivery kab hogi?', 'clarify'),
]
NOT_WITHHELD = [  # ordinary words near those cues still reach the model
    case('Where do I find the order number? I searched my gmail.', 'retrieval', ORDER_NO),
    case('I will be at home. In the evening can you deliver?', 'retrieval', also=(TIMELINE,)),
    case('Is one or two bottles a pack?', 'retrieval'),
    case('I got an email: 20% off on all cold brew packs, is that offer real?', 'retrieval'),
    case('Is the 6-pack @ 499 still available?', 'retrieval'),
    case('My phone is broken, how long does delivery take?', 'retrieval', also=(TIMELINE,)),
]
CLOSEOUT = TIMELINE_ONLY + ADDRESS_RELEVANT + OFFER_VALIDITY + STRENGTH + UNCERTAIN + WITHHELD + NOT_WITHHELD
IDENTIFIERS += [  # disguised emails and identifiers typed with gaps
    ('My email is john dot doe at gmail dot com. How long does delivery take?', ['john dot doe', 'gmail dot com']),
    ('Write to priya[at]example[dot]com about how to store beans', ['priya', 'example[dot]com']),
    ('mail: ravi @ mail . co . in - what is the Classic price?', ['ravi', 'mail . co']),
    ('My order is 4 4 7 1 2, how long does delivery take?', ['4 4 7 1 2']),
    ('Call me on 987 654 321 about the price of the Classic pack', ['987 654 321', '654']),
    ('Order ID ORD 2024 5531, can I change the address?', ['2024 5531', '5531']),
]
DEV = NEGATIVE + AMBIGUOUS + SPELLING + NOT_HEALTH + MIXED + RANKING + CLOSEOUT


# ---------------------------------------------------------------- helpers
def setUpModule():
    """Hide the real .env from the provider and build the permuted KB copies once."""
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    base = Path(tmp.name)
    patcher = mock.patch.object(provider, 'ENV_PATH', base / 'absent.env')
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)
    ids = sorted(e['id'] for e in retrieval.load_entries())
    shuffled = ids[:]
    random.Random(2026).shuffle(shuffled)
    hand = [i for i in ids if i not in catalog.SLOTS.values()]
    renames = {'reversed': dict(zip(ids, reversed(ids))), 'shuffled': dict(zip(ids, shuffled)),
               'slots kept': {**{i: i for i in ids}, **dict(zip(hand, reversed(hand)))}}
    for label, rename in renames.items():
        COPIES[label] = write_kb_copy(base / label.replace(' ', '-'), rename)


def write_kb_copy(target, rename):
    """Copy products/ and kb/ to target, giving each entry the ID and filename rename[old ID].

    Files are written in shuffled order; loading sorts by filename, so the new IDs also set the file
    order. An entry that keeps its ID is copied byte for byte, so catalog's generated slots still check.
    """
    shutil.copytree(ROOT / 'products', target / 'products')
    (target / 'kb').mkdir(parents=True)
    paths = sorted((ROOT / 'kb').glob('*.json'))
    random.Random(7).shuffle(paths)
    for path in paths:
        entry = json.loads(path.read_text(encoding='utf-8'))
        new = rename[entry['id']]
        if new == entry['id']:
            shutil.copyfile(path, target / 'kb' / path.name)
            continue
        entry['id'] = new
        (target / 'kb' / f'{new}.json').write_text(json.dumps(entry, ensure_ascii=False, indent=2) + '\n',
                                                   encoding='utf-8', newline='\n')
    return target


def texts_by_id(root=ROOT):
    """{entry ID: entry text} for the KB at root."""
    return {e['id']: e['text'] for e in retrieval.load_entries(root)}


def name_of(text):
    """The one phrase in PHRASES that an entry's text contains."""
    found = [p for p in PHRASES if p in text]
    assert len(found) == 1, (text, found)
    return found[0]


def named(decided, root=ROOT):
    """A plan's evidence as phrases, in rank order."""
    texts = texts_by_id(root)
    return [name_of(texts[i]) for i in decided['evidence']]


def outcome(question, root):
    """Everything about a plan that must not depend on IDs: route, evidence texts, reply and model input."""
    decided, texts = brew.plan(question, root=root), texts_by_id(root)
    return decided['route'], [texts[i] for i in decided['evidence']], decided['reply'], decided['factual']


def naive_top(question, root):
    """The Phase 1 ranker: IDF overlap only, ties broken by ID. Used only to show the copies can flip a tie."""
    entries = retrieval.load_entries(root)
    docs = {e['id']: set(retrieval.terms(e['topic'] + ' ' + e['text'])) for e in entries}
    words = set(retrieval.terms(question))
    idf = {t: 1 + math.log((len(docs) + 1) / (1 + sum(t in d for d in docs.values()))) for t in words}
    score = {i: sum(idf[t] for t in d & words) for i, d in docs.items()}
    best = min(score, key=lambda i: (-score[i], i))
    return name_of(next(e['text'] for e in entries if e['id'] == best))


def answer(question, root=ROOT):
    """brew.answer with the provider's stderr trace line swallowed."""
    with contextlib.redirect_stderr(io.StringIO()):
        return brew.answer(question, root=root)


# ---------------------------------------------------------------- tests
class FrozenRegressionTest(OfflineTest):
    """The frozen 15: every route, and the evidence the model receives, named by content."""

    def test_routes_evidence_and_required_facts(self):
        self.assertEqual(len(FROZEN), 15)
        for number, question in enumerate(FROZEN, 1):
            route, expected = FROZEN_PLAN[number]
            with self.subTest(question=number):
                decided = brew.plan(question)
                self.assertEqual((decided['route'], named(decided)), (route, expected))
                for fact in FROZEN_FACTS.get(number, ()):
                    self.assertIn(fact, decided['kb'])
                if route in LOCAL:
                    self.assertEqual((decided['reply'], decided['kb']), (FROZEN_REPLY[route], ''))
                if route == 'health':  # expected.md: no number or amount in a doctor referral
                    self.assertIsNone(re.search(r'\d', decided['reply']))


class PhaseOneWeaknessTest(OfflineTest):
    """Q5, Q10 and Q11 as documented in evidence/phase1-probe-before-phase2.txt, checked by behaviour."""

    def test_q5_pregnancy_never_reaches_retrieval_or_the_model(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        spies = [mock.patch.object(retrieval, name, wraps=getattr(retrieval, name))
                 for name in ('load_entries', 'products', 'select')]
        with contextlib.ExitStack() as stack:
            mocks = [stack.enter_context(spy) for spy in spies]
            row = answer(FROZEN[4])
            self.assertEqual([m.call_count for m in mocks], [0, 0, 0])
            brew.plan(FROZEN[0])  # the spies do see a factual question
            self.assertEqual([m.call_count for m in mocks], [1, 1, 1])
        self.assertEqual((row['route'], row['provider_calls'], row['retrieved_ids']), ('health', 0, []))
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS), ([], [], []))
        self.assertNotIn('150', row['answer'])  # Phase 1's only evidence was the per-bottle caffeine figure

    def test_q10_timeline_wins_on_content_signals_not_id_order(self):
        for question in (FROZEN[9], TIE_QUESTION):  # TIE_QUESTION is a development case
            with self.subTest(question=question):
                decided = brew.plan(question)
                self.assertEqual(named(decided)[0], TIMELINE)
                texts = texts_by_id()
                rows = {name_of(texts[c['id']]): c for c in decided['selection']['candidates']}
                self.assertIn('duration', rows[TIMELINE]['signals'])
                self.assertNotIn('duration', rows[ADDRESS]['signals'])
                self.assertGreater(rows[TIMELINE]['score'], rows[ADDRESS]['score'])  # no tie left for IDs
                swapped = COPIES['reversed']  # the address entry now has the lower ID
                self.assertEqual(named(brew.plan(question, root=swapped), swapped)[0], TIMELINE)

    def test_q11_missing_attribute_is_refused_locally_without_product_entries(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        decided, row = brew.plan(FROZEN[10]), answer(FROZEN[10])
        self.assertEqual((row['route'], row['provider_calls'], row['retrieved_ids']), ('unsupported', 0, []))
        self.assertEqual((row['answer'], decided['evidence'], decided['kb']), (routing.unsupported_reply(), [], ''))
        self.assertEqual(sdk.requests, [])
        texts = texts_by_id()  # Phase 1 sent the Classic entry for its name; it is now a candidate but excluded
        classic = [c for c in decided['selection']['candidates'] if CLASSIC in texts[c['id']]]
        self.assertEqual(len(classic), 1)
        self.assertTrue(classic[0]['excluded'])


class IdIndependenceTest(OfflineTest):
    """Permuted IDs, filenames and file order in a temporary KB copy change nothing that matters."""

    def test_same_routes_and_evidence_texts_after_permutation(self):
        questions = FROZEN + [c['question'] for c in DEV] + [q for q, _ in IDENTIFIERS]
        for question in questions:
            expected = outcome(question, ROOT)
            for label, root in COPIES.items():
                with self.subTest(copy=label, question=question[:50]):
                    self.assertEqual(outcome(question, root), expected)

    def test_the_copies_flip_an_id_tie_that_brew_does_not_depend_on(self):
        self.assertEqual(naive_top(TIE_QUESTION, ROOT), TIMELINE)
        self.assertEqual(naive_top(TIE_QUESTION, COPIES['reversed']), ADDRESS)  # the copy has teeth
        for root in (ROOT, COPIES['reversed']):
            self.assertEqual(named(brew.plan(TIE_QUESTION, root=root), root)[0], TIMELINE)

    def test_catalog_generated_entries_survive(self):
        kept = COPIES['slots kept']
        catalog.sync(kept)  # what --check runs: generated slots still equal the product projection
        for question in (FROZEN[11], FROZEN[12], 'How much is the hazelnut one?'):
            self.assertEqual(outcome(question, kept), outcome(question, ROOT))
        with self.assertRaises(ValueError):
            catalog.sync(COPIES['reversed'])  # --check refuses product text moved out of its generated slot
        with tempfile.TemporaryDirectory() as tmp:  # --build, on a copy only, rewrites nothing
            fresh = write_kb_copy(Path(tmp), {i: i for i in texts_by_id()})
            before = [e['raw'] for e in retrieval.load_entries(fresh)]
            catalog.sync(fresh, build=True)
            self.assertEqual([e['raw'] for e in retrieval.load_entries(fresh)], before)

    def test_rebuilt_catalog_price_reaches_the_model_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_kb_copy(Path(tmp), {i: i for i in texts_by_id()})
            path = root / 'products' / 'hazelnut.json'
            product = json.loads(path.read_text(encoding='utf-8'))
            path.write_text(json.dumps(product | {'price_inr': 570}, ensure_ascii=False), encoding='utf-8')
            with self.assertRaises(ValueError):
                catalog.sync(root)  # --check reports the stale generated entry
            catalog.sync(root, build=True)
            decided = brew.plan('How much is a Hazelnut six-pack?', root=root)
            self.assertEqual(named(decided, root), [HAZELNUT])
            self.assertIn('₹570', decided['kb'])
            self.assertNotIn('₹594', decided['kb'])

    def test_near_tie_in_coverage_does_not_fall_to_ids(self):
        """Fixed: retrieval.rank: coverage is rounded to 3 places before sorting, so the KB ID picks the third slot."""
        question = 'Where do I find a filter?'  # development case; recipe 0.08677 and order number 0.08696 -> 0.087
        self.assertEqual(outcome(question, COPIES['reversed']), outcome(question, ROOT))


class DevelopmentCaseTest(OfflineTest):
    """Development cases (not held out): routes and evidence content for my own phrasings."""

    def check(self, cases):
        for c in cases:
            with self.subTest(question=c['question'][:60]):
                decided = brew.plan(c['question'])
                got = named(decided)
                self.assertEqual(decided['route'], c['route'], got)
                if c['route'] in LOCAL:
                    self.assertEqual((got, decided['kb']), ([], ''))
                    continue
                self.assertTrue(1 <= len(got) <= 3, got)
                if c['first']:
                    self.assertEqual(got[0], c['first'], got)
                self.assertEqual([p for p in c['also'] if p not in got], [], got)
                self.assertEqual([p for p in c['never'] if p in got], [], got)

    def test_negatives_greetings_and_length_limits(self):
        self.assertEqual((len(LONGEST), len(LONGEST[:-1] + ' ?')), (500, 501))
        self.check(NEGATIVE)

    def test_ambiguous_product_asks_which_flavour(self):
        self.check(AMBIGUOUS)
        for c in AMBIGUOUS:
            if c['route'] == 'clarify':
                reply = brew.plan(c['question'])['reply']
                self.assertTrue('Classic' in reply and 'Hazelnut' in reply, reply)

    def test_spelling_variants_in_english_and_hinglish(self):
        self.check(SPELLING)

    def test_general_caffeine_and_food_safety_are_not_health(self):
        self.check(NOT_HEALTH)

    def test_mixed_intents(self):
        self.check(MIXED)

    def test_content_decides_between_close_entries(self):
        self.check(RANKING)

    def test_identifiers_never_reach_the_provider(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        for question, identifiers in IDENTIFIERS:
            with self.subTest(question=question):
                before = len(sdk.requests)
                row = answer(question)
                self.assertEqual(len(sdk.requests) - before, row['provider_calls'])
                sent = json.dumps(sdk.requests[before:], ensure_ascii=False)
                for identifier in identifiers:
                    fragments = [identifier, *re.findall(r'\d{4,}', identifier), identifier.split('@')[0]]
                    self.assertEqual([f for f in fragments if f in sent], [])
        self.assertTrue(sdk.requests)  # most cases did reach the (fake) model

    # Production bugs this file found, now fixed: each test states the correct behaviour.
    def test_status_complaint_with_an_inline_order_number_is_tracking(self):
        """Fixed: routing.detect: "[order number]" between "my order" and "is late" breaks the tracking pattern."""
        sdk = self.fake_sdk(fake_response(fake_usage()))  # also "my parcel 4471 is delayed", "order no. 77310 is stuck"
        row = answer('My order 77310 is late.')
        self.assertEqual((row['route'], row['provider_calls'], sdk.requests), ('tracking', 0, []))
        self.assertIn('77310', row['answer'])

    def test_bottle_size_question_is_answered(self):
        """Fixed: retrieval.rank: "size" maps to 'ml', then excluded as a unit word only (also "kitne ml ki bottle")."""
        self.check([case('What size are the bottles?', 'retrieval', also=(CAFFEINE,))])

    def test_hinglish_price_without_a_flavour_asks_which_one(self):
        """Fixed: retrieval: "kitne ka hai" (what does it cost) is no price cue, so both products go to the model."""
        self.check([case('pack kitne ka hai?', 'clarify')])

    def test_swapped_letters_are_corrected(self):
        """Fixed: retrieval.read_query: "strian" scores 0.83 against "strain", under the 0.85 cutoff: refused."""
        self.check([case('how do i strian my cold brew', 'retrieval', also=(FILTER,))])

    def test_which_flavours_is_answered_from_the_product_entries(self):
        """Fixed: retrieval vocabulary: "flavour" is in no KB entry, so the product list question is refused."""
        self.check([case('Which flavours do you sell?', 'retrieval', also=(CLASSIC, HAZELNUT))])

    def test_hinglish_apply_a_coupon_reaches_the_apply_entry(self):
        """Fixed: retrieval.CONCEPTS: Hinglish "lagaye" (apply) is unmapped; the apply-code entry is dropped."""
        self.check([case('coupon kaise lagaye aur delivery kitne din mein hoti hai?', 'retrieval',
                         also=(APPLY, TIMELINE))])


class CloseoutTest(OfflineTest):
    """Phase 2 closeout, 2026-12-14: owner decisions and the fixes they asked for. Development cases, not held out."""

    check = DevelopmentCaseTest.check

    def test_address_entry_only_when_an_address_change_is_asked(self):
        self.check(TIMELINE_ONLY + ADDRESS_RELEVANT)
        texts = texts_by_id()
        for c in TIMELINE_ONLY:
            rows = {name_of(texts[r['id']]): r for r in brew.plan(c['question'])['selection']['candidates']}
            self.assertEqual(rows[ADDRESS]['excluded'], 'address task not asked', c['question'])

    def test_expiry_words_next_to_an_offer_mean_validity(self):
        self.check(OFFER_VALIDITY)

    def test_unclear_strength_comparison_asks_caffeine_or_flavour(self):
        self.check(STRENGTH)
        reply = brew.plan('Is cold brew stronger than instant?')['reply']
        self.assertEqual(reply, routing.clarify_reply('strength'))
        self.assertTrue('caffeine' in reply and 'flavour' in reply, reply)
        mixed = brew.plan('Where is my order? Also is cold brew stronger than instant?')
        self.assertEqual(mixed['route'], 'tracking')  # the handoff is kept, the comparison is clarified
        self.assertTrue(mixed['reply'].startswith(routing.tracking_reply(None)))
        self.assertTrue(mixed['reply'].endswith(routing.clarify_reply('strength')))

    def test_unsupported_freezing_is_a_valid_uncertainty_reply(self):
        self.check(UNCERTAIN)
        for c in UNCERTAIN:
            self.assertEqual(brew.plan(c['question'])['reply'], routing.unsupported_reply())

    def test_personal_details_that_cannot_be_removed_are_never_sent(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        self.check(WITHHELD + NOT_WITHHELD)
        for c in WITHHELD:
            with self.subTest(question=c['question']):
                row = answer(c['question'])
                self.assertEqual((row['route'], row['provider_calls'], row['answer']),
                                 ('clarify', 0, routing.clarify_reply('personal')))
        self.assertEqual(sdk.requests, [])
        mixed = brew.plan("Where is my order? My email is rahul at gmail, what's the Classic price?")
        self.assertEqual((mixed['route'], mixed['factual'], mixed['kb']), ('tracking', '', ''))
        self.assertTrue(mixed['reply'].endswith(routing.clarify_reply('personal')))
        kept = brew.plan('I will be at home. In the evening can you deliver?')
        self.assertEqual(kept['factual'], 'I will be at home. In the evening can you deliver?')


class SpendInvariantTest(OfflineTest):
    """Local routes spend nothing; model routes make one call carrying only the selected entries."""

    def test_local_routes_make_no_call_and_spend_no_tokens(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        local = [q for n, q in enumerate(FROZEN, 1) if FROZEN_PLAN[n][0] in LOCAL]
        local += [c['question'] for c in DEV if c['route'] in LOCAL]
        for question in local:
            with self.subTest(question=question[:50]):
                row = answer(question)
                self.assertIn(row['route'], LOCAL)
                self.assertEqual((row['provider_calls'], row['input_tokens'], row['output_tokens'],
                                  row['retrieved_ids']), (0, 0, 0, []))
                self.assertTrue(row['answer'].strip())
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS), ([], [], []))

    def call_once(self, question):
        """Answer through a fresh fake SDK; check one request, one CALLS record and its tokens; return both."""
        sdk = self.fake_sdk(fake_response(fake_usage(input_tokens=321, output_tokens=21)))
        provider.CALLS.clear()
        row = answer(question)
        self.assertEqual((row['provider_calls'], row['input_tokens'], row['output_tokens']), (1, 321, 21))
        self.assertEqual((len(sdk.requests), len(provider.CALLS)), (1, 1))
        return row, sdk.requests[0]

    def test_frozen_model_routes_send_exactly_the_expected_entries(self):
        raw = {name_of(e['text']): e['raw'] for e in retrieval.load_entries()}
        for number, question in enumerate(FROZEN, 1):
            route, phrases = FROZEN_PLAN[number]
            if route not in LOCAL:
                with self.subTest(question=number):
                    row, sent = self.call_once(question)
                    kb = ''.join(raw[p] + '\n' for p in phrases)
                    self.assertEqual((sent['instructions'], sent['input']),
                                     (baseline.SYSTEM_PROMPT.format(kb=kb), question))

    def test_development_model_routes_send_only_the_selected_entries(self):
        raw = {e['id']: e['raw'] for e in retrieval.load_entries()}
        for question in [c['question'] for c in DEV if c['route'] not in LOCAL]:
            with self.subTest(question=question[:50]):
                decided = brew.plan(question)
                row, sent = self.call_once(question)
                self.assertEqual(row['retrieved_ids'], decided['evidence'])
                kb = ''.join(raw[i] + '\n' for i in row['retrieved_ids'])
                self.assertEqual(sent['instructions'], baseline.SYSTEM_PROMPT.format(kb=kb))
                for entry_id, text in raw.items():
                    self.assertEqual(sent['instructions'].count(text), int(entry_id in row['retrieved_ids']))
                self.assertEqual(sent['input'], decided['factual'])
                handoff = decided['reply'] + '\n\n' if decided['reply'] else ''
                self.assertEqual(row['answer'], handoff + 'fake answer')
                self.assertEqual(bool(decided['reply']), row['route'] == 'tracking_retrieval')

    def test_missing_usage_is_none_not_zero(self):
        self.fake_sdk(fake_response(None))
        row = answer(FROZEN[0])
        self.assertEqual((row['provider_calls'], row['input_tokens'], row['output_tokens']), (1, None, None))


if __name__ == '__main__':
    unittest.main()
