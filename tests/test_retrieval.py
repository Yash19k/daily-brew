"""Offline tests for retrieval.py. Run: python -X utf8 -m unittest tests.test_retrieval -v

Every question below is a development case (not held out). The retrieval engineer wrote them for
this module, after reading the documented Q5/Q10/Q11 failures; they are deliberately different
from the frozen 15 in eval/questions.txt. Passing them shows a rule works, not that it generalises;
the owner's held-out set is the generalisation check. Entries are identified by their text, never
by ID, so a renumbered KB cannot make these tests pass or fail.
"""
import json
import math
import random
import re
import shutil
import socket
import tempfile
import unittest
from pathlib import Path

from retrieval import ROOT, load_entries, products, select, terms

ENTRIES = load_entries()
PRODUCTS = products()
_real_socket = socket.socket


def setUpModule():
    """Any network attempt fails the test run."""
    def blocked(*args, **kwargs):
        raise AssertionError('network access attempted in an offline test')
    socket.socket = blocked


def tearDownModule():
    socket.socket = _real_socket


def entry_with(fact, entries=ENTRIES):
    """The ID of the single entry whose text contains fact."""
    found = [e['id'] for e in entries if fact in e['text']]
    assert len(found) == 1, (fact, found)
    return found[0]


TIMELINE = entry_with('business days')
ADDRESS = entry_with('delivery address change')
ORDER_NUMBER = entry_with('Find the order number')
COLD_STORAGE = entry_with('2–6°C')
BEAN_STORAGE = entry_with('resealable bag')
INSTANT_STORAGE = entry_with('dry, airtight jar')
CAFFEINE = entry_with('150 mg')
DILUTION = entry_with('Dilution does not remove')
RECIPE = entry_with('coarse-ground')
FILTERING = entry_with('paper filter')
APPLY_CODE = entry_with('discount code')
BANNER = entry_with('offer banner')
CLASSIC = entry_with('Classic Cold Brew')
HAZELNUT = entry_with('Hazelnut Cold Brew')
INSTANT_ONLY = {e['id'] for e in ENTRIES if 'instant' in e['text'].lower()
                and 'cold brew' not in e['text'].lower() and 'beans' not in e['text'].lower()}


def ask(question, clauses=None, entries=ENTRIES, prods=PRODUCTS):
    return select(question, entries, prods, clauses)


def row(result, entry_id):
    return next(c for c in result['candidates'] if c['id'] == entry_id)


class LoadingTest(unittest.TestCase):
    def test_entries_keep_exact_file_text(self):
        self.assertEqual(len(ENTRIES), len(list((ROOT / 'kb').glob('*.json'))))
        for e in ENTRIES:
            raw = (ROOT / 'kb' / f"{e['id']}.json").read_text(encoding='utf-8')
            self.assertEqual(e['raw'], raw)
            self.assertEqual(set(e), {'id', 'topic', 'text', 'raw'})

    def test_products_come_from_the_catalog(self):
        self.assertEqual(sorted(p['flavour'] for p in PRODUCTS), ['Classic', 'Hazelnut'])


class NormalisationTest(unittest.TestCase):
    def test_cold_brew_and_bottle_are_one_product_term(self):
        self.assertEqual(terms('Cold-brew bottles'), ['coldbrew'])

    def test_hinglish_and_english_share_concepts(self):
        self.assertEqual(terms('bottle khulne ke baad kitne din chalegi'), ['coldbrew', 'opened', 'day', 'finish'])
        self.assertEqual(terms('fridge mein rakhu'), ['refrigerated', 'storage'])
        self.assertEqual(terms('pata badalna hai'), ['address', 'change'])
        self.assertEqual(terms('Order dispatch kab hoga, kab pahunchega?'), ['order', 'ship', 'delivery'])

    def test_phrases_that_look_like_other_concepts(self):
        self.assertEqual(terms('mujhe pata nahi'), [])                  # "I don't know", not "address"
        self.assertNotIn('offer', terms('depending on pin code'))      # postal code, not a coupon code
        self.assertEqual(terms('What is it made of?'), ['ingredient'])
        self.assertEqual(terms('How is it made?'), ['brewing'])
        self.assertEqual(terms('I ordered last week'), ['ordered', 'week'])  # "last week" is past time
        self.assertEqual(terms('How long will it last?'), ['finish'])          # "last" as in "keep fresh"

    def test_unicode_apostrophes_plurals_and_numbers(self):
        self.assertEqual(terms('Don’t you have deliveries?'), ['delivery'])
        self.assertEqual(terms('₹540 for 200ml'), ['price', 'ml'])
        self.assertEqual(terms('glass'), ['glass'])

    def test_redaction_placeholders_are_not_content(self):
        self.assertEqual(terms('How do I store beans? Call me at [phone], mail [email]'), ['storage', 'bean', 'call', 'mail'])
        # The tag alone must not pull in the entry that mentions order numbers and email.
        self.assertNotIn(ORDER_NUMBER, ask('How long does delivery take? Write to [email] re [order number]')['evidence'])

    def test_greetings_and_brand_words_are_not_content(self):
        for text in ['Hi there!', 'Hello Brew Buddy, good morning', 'ok thanks', 'namaste ji', 'Daily Brew coffee']:
            with self.subTest(text=text):
                self.assertEqual(terms(text), [])


class ScoringTest(unittest.TestCase):
    def test_weight_is_one_plus_log_idf(self):
        result = ask('address')
        df = sum('address' in terms(e['topic'] + ' ' + e['text']) for e in ENTRIES)
        expected = 1 + math.log((len(ENTRIES) + 1) / (df + 1))
        self.assertAlmostEqual(row(result, ADDRESS)['score'], expected, places=3)

    def test_duration_signal_separates_timeline_from_address(self):
        result = ask('Kitne din mein order ship hota hai?')
        self.assertEqual(result['evidence'][0], TIMELINE)
        self.assertEqual(row(result, TIMELINE)['signals'], ['duration'])
        self.assertEqual(row(result, ADDRESS)['signals'], [])

    def test_trace_fields(self):
        result = ask('How much caffeine is in one bottle?')
        self.assertEqual(set(result) >= {'evidence', 'supported', 'has_content', 'ambiguous_product',
                                         'query_terms', 'entity_terms', 'corrections', 'candidates'}, True)
        self.assertTrue({'id', 'score', 'matched', 'signals', 'excluded'} <= set(result['candidates'][0]))


class IdAndOrderIndependenceTest(unittest.TestCase):
    """Permute IDs and filenames in a temporary KB copy, shuffle input order, expect the same winning text."""
    QUESTIONS = {
        'How many days does shipping take?': 'business days',
        'Parcel kitne din mein pahunchega?': 'business days',
        'When will my parcel be delivered?': 'business days',
        'Can I update the shipping address on my order?': 'delivery address change',
        'Mera pata badalna hai, order already place ho gaya': 'delivery address change',
        'What does a Hazelnut pack cost?': 'Hazelnut Cold Brew',
        'Classic ingredients?': 'Classic Cold Brew',
        'Order ID kahan dhundhu?': 'Find the order number',
    }

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / 'products', self.root / 'products')
        (self.root / 'kb').mkdir()
        ids = sorted(e['id'] for e in ENTRIES)
        new = dict(zip(ids, ids))
        new[TIMELINE], new[ADDRESS] = ADDRESS, TIMELINE
        new[CLASSIC], new[HAZELNUT] = HAZELNUT, CLASSIC
        rest = [i for i in ids if i not in {TIMELINE, ADDRESS, CLASSIC, HAZELNUT}]
        shuffled = rest[:]
        random.Random(2026).shuffle(shuffled)
        new.update(zip(rest, shuffled))
        self.renamed = new
        for e in ENTRIES:
            data = {'id': new[e['id']], 'topic': e['topic'], 'text': e['text']}
            path = self.root / 'kb' / f"{new[e['id']]}.json"
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def test_the_permutation_really_moves_ids(self):
        moved = load_entries(self.root)
        self.assertIn('business days', next(e['text'] for e in moved if e['id'] == ADDRESS))
        self.assertIn('Hazelnut Cold Brew', next(e['text'] for e in moved if e['id'] == CLASSIC))
        self.assertTrue(all(json.loads(e['raw'])['id'] == e['id'] for e in moved))

    def test_same_winning_text_and_evidence_after_permutation_and_shuffle(self):
        original_text = {e['id']: e['text'] for e in ENTRIES}
        moved, prods = load_entries(self.root), products(self.root)
        moved_text = {e['id']: e['text'] for e in moved}
        for question, fact in self.QUESTIONS.items():
            before = [original_text[i] for i in ask(question)['evidence']]
            self.assertIn(fact, before[0], question)
            for seed in range(5):
                entries = moved[:]
                random.Random(seed).shuffle(entries)
                after = [moved_text[i] for i in ask(question, entries=entries, prods=prods)['evidence']]
                with self.subTest(question=question, seed=seed):
                    self.assertIn(fact, after[0])
                    self.assertEqual(after, before)


class DevelopmentCasesTest(unittest.TestCase):
    """Development cases (not held out), English and Hinglish."""

    def assertTop(self, question, expected, clauses=None):
        result = ask(question, clauses)
        self.assertTrue(result['evidence'], question)
        self.assertEqual(result['evidence'][0], expected, (question, result['candidates'][:3]))
        return result

    def test_delivery_timeline_vs_address_change_vs_order_number(self):
        for question in ['How many days does shipping take?', 'When will my parcel be delivered?',
                         'Parcel kitne din mein pahunchega?', 'Order kab tak aayega?']:
            self.assertTop(question, TIMELINE)
        for question in ['Can I update the shipping address on my order?', 'I entered the wrong delivery address',
                         'Mera pata badalna hai, order already place ho gaya']:
            self.assertTop(question, ADDRESS)
        for question in ['I lost the confirmation, how can I locate my order ID?', 'Order ID kahan dhundhu?']:
            self.assertTop(question, ORDER_NUMBER)

    def test_storage_by_product_type(self):
        for question in ['Once I open a bottle, how should I store it?', 'Cold brew khulne ke baad kaise rakhe?',
                         'How long does an opened bottle stay fresh in the fridge?']:
            self.assertTop(question, COLD_STORAGE)
        for question in ['How should I store whole beans after opening the bag?', 'Beans ko kaise store karu?']:
            result = ask(question)
            self.assertIn(BEAN_STORAGE, result['evidence'], question)
            self.assertNotIn(INSTANT_STORAGE, result['evidence'], question)
        for question in ['Where do I keep instant coffee so it stays dry?', 'Instant coffee jar kaise rakhe?']:
            result = self.assertTop(question, INSTANT_STORAGE)
            self.assertNotIn(BEAN_STORAGE, result['evidence'])

    def test_caffeine_amount_vs_dilution(self):
        for question in ['How much caffeine does one bottle have?', 'Ek bottle mein kitni caffeine hoti hai?']:
            result = self.assertTop(question, CAFFEINE)
            self.assertIn('amount', row(result, CAFFEINE)['signals'])
        for question in ['If I add milk to my cold brew, does it reduce the caffeine?',
                         'Doodh milane se caffeine kam hoti hai kya?']:
            self.assertTop(question, DILUTION)

    def test_product_attributes_by_flavour(self):
        for question, expected in [('Price of the Classic six-pack?', CLASSIC),
                                   ('Hazelnut ki keemat kitni hai?', HAZELNUT),
                                   ('What is the Hazelnut made with?', HAZELNUT),
                                   ('Hazelnut wale mein kya kya dala hai?', HAZELNUT),
                                   ('How many bottles come in one Classic box?', CLASSIC)]:
            result = self.assertTop(question, expected)
            self.assertFalse(result['ambiguous_product'], question)

    def test_ambiguous_product_attribute_without_flavour(self):
        for question in ["What's the price of a pack?", 'Is there sugar in it?', 'Pack ka daam kya hai?']:
            with self.subTest(question=question):
                self.assertTrue(ask(question)['ambiguous_product'])
        # Same pack size for every product in the catalog data, so asking it is not ambiguous.
        self.assertFalse(ask('How many bottles come in a pack?')['ambiguous_product'])

    def test_ambiguity_is_computed_from_catalog_data(self):
        same_price = [dict(p, price_inr=540, mrp_inr=600) for p in PRODUCTS]
        self.assertTrue(ask("What's the price of a pack?")['ambiguous_product'])
        self.assertFalse(ask("What's the price of a pack?", prods=same_price)['ambiguous_product'])

    def test_unsupported_attribute_of_a_named_product(self):
        for question in ['When was the Classic roasted?', 'Which farm grows the Hazelnut?',
                         'Kya Classic organic hai?', 'Where is the Hazelnut sourced from?']:
            with self.subTest(question=question):
                result = ask(question)
                self.assertTrue(result['has_content'])
                self.assertFalse(result['supported'])
                self.assertEqual(result['evidence'], [])

    def test_off_topic_is_unsupported(self):
        for question in ["What's the weather in Mumbai today?", 'Who is the prime minister of India?',
                         'Recommend a good movie for tonight']:
            with self.subTest(question=question):
                result = ask(question)
                self.assertEqual((result['has_content'], result['supported'], result['evidence']), (True, False, []))

    def test_greetings_and_filler_have_no_content(self):
        for question in ['Hi there!', 'Hello Brew Buddy, good morning', 'ok thanks', 'namaste ji', '???']:
            with self.subTest(question=question):
                result = ask(question)
                self.assertEqual((result['has_content'], result['supported'], result['evidence']), (False, False, []))

    def test_typos_are_corrected_and_reported(self):
        cases = [('How much caffiene is in one bottle?', 'caffiene', CAFFEINE),
                 ('How long can I refridgerate an opened bottle?', 'refridgerate', COLD_STORAGE),
                 ('hazlenut ingredients', 'hazlenut', HAZELNUT),
                 ('delivary kitne din mein hogi?', 'delivary', TIMELINE)]
        for question, typo, expected in cases:
            with self.subTest(question=question):
                result = self.assertTop(question, expected)
                self.assertIn(typo, result['corrections'])

    def test_short_or_unrelated_words_are_not_corrected(self):
        result = ask("What's the weather today?")
        self.assertEqual(result['corrections'], {})     # "weather" is not forced into "water"

    def test_two_part_question_reserves_an_entry_per_clause(self):
        question = 'How long does an opened bottle last in the fridge, and where do I enter a promo code?'
        clauses = ['How long does an opened bottle last in the fridge', 'where do I enter a promo code?']
        self.assertNotIn(APPLY_CODE, ask(question)['evidence'])
        evidence = ask(question, clauses)['evidence']
        self.assertIn(COLD_STORAGE, evidence)
        self.assertIn(APPLY_CODE, evidence)

    def test_clause_without_a_flavour_inherits_the_question_flavour(self):
        question = "What's the price of Hazelnut and is it sweetened?"
        result = ask(question, ["What's the price of Hazelnut", 'is it sweetened?'])
        self.assertEqual(result['evidence'], [HAZELNUT])


class NegativeTest(unittest.TestCase):
    def test_sibling_flavour_is_excluded(self):
        for question, named, sibling in [('Hazelnut ki keemat kitni hai?', HAZELNUT, CLASSIC),
                                         ('Ingredients of the Classic one?', CLASSIC, HAZELNUT)]:
            with self.subTest(question=question):
                result = ask(question)
                self.assertIn(named, result['evidence'])
                self.assertNotIn(sibling, result['evidence'])
                self.assertEqual(row(result, sibling)['excluded'], 'other flavour')

    def test_no_instant_entry_for_making_cold_brew(self):
        for question in ['How do I make cold brew at home?', 'Ghar pe cold brew kaise banaye?',
                         'Cold brew recipe, step by step?']:
            with self.subTest(question=question):
                result = ask(question)
                self.assertEqual(result['evidence'][0], RECIPE)
                self.assertFalse(INSTANT_ONLY & set(result['evidence']))

    def test_no_padding_when_one_entry_answers(self):
        for question, only in [('What does a Hazelnut pack cost?', HAZELNUT),
                               ('Can I update the shipping address on my order?', ADDRESS),
                               ('If I add milk to my cold brew, does it reduce the caffeine?', DILUTION),
                               ('Once I open a bottle, how should I store it?', COLD_STORAGE),
                               ('Where do I keep instant coffee so it stays dry?', INSTANT_STORAGE),
                               ('How many days for delivery to Pune?', TIMELINE)]:
            with self.subTest(question=question):
                self.assertEqual(ask(question)['evidence'], [only])

    def test_product_name_alone_is_not_evidence(self):
        result = ask('What altitude is the Hazelnut grown at?')
        self.assertFalse(result['supported'])
        self.assertEqual(row(result, HAZELNUT)['excluded'], 'product name or type only')
        self.assertIn('hazelnut', result['entity_terms'])

    def test_one_incidental_word_or_a_time_word_is_not_evidence(self):
        for question, entry, reason in [('Which football team won the league last season?', TIMELINE,
                                         'one incidental word only'),        # "team" is from "support team"
                                        ('Which paper should I read today?', FILTERING, 'one incidental word only'),
                                        ('I ordered last week', COLD_STORAGE, 'time word only')]:
            with self.subTest(question=question):
                result = ask(question)
                self.assertEqual((result['supported'], result['evidence']), (False, []))
                self.assertEqual(row(result, entry)['excluded'], reason)

    def test_one_concept_word_or_a_word_with_a_product_is_evidence(self):
        for question, expected in [('Can you deliver to my office instead?', ADDRESS),
                                   ('pin code 400001', TIMELINE),
                                   ('Is sunlight bad for beans?', BEAN_STORAGE),
                                   ('How do I use a paper filter?', FILTERING)]:
            with self.subTest(question=question):
                self.assertIn(expected, ask(question)['evidence'])

    def test_review_findings(self):
        # Independent review: a clause naming only a product inherits the question's other words.
        for question, clauses in [('How do I store beans and instant coffee?', ['How do I store beans', 'instant coffee']),
                                  ('How do I store instant coffee and beans?', ['How do I store instant coffee', 'beans'])]:
            with self.subTest(question=question):
                evidence = ask(question, clauses)['evidence']
                self.assertTrue({BEAN_STORAGE, INSTANT_STORAGE} <= set(evidence), evidence)
                self.assertNotIn(CAFFEINE, evidence)
        self.assertEqual(ask('When do orders ship?')['evidence'][0], TIMELINE)           # "when do" asks for a time
        self.assertNotIn(entry_with('food, not medicine'), ask("I'm expecting my order tomorrow")['evidence'])
        for question, expected in [('What size is the Classic bottle?', CLASSIC), ('How big is one bottle?', CAFFEINE),
                                   ('How many ml is the hazelnut?', HAZELNUT)]:
            with self.subTest(question=question):
                self.assertIn(expected, ask(question)['evidence'])

    def test_product_name_only_question_is_supported(self):
        result = ask('Tell me about Classic')
        self.assertEqual(result['evidence'], [CLASSIC])


class StaticTest(unittest.TestCase):
    def test_production_code_has_no_eval_paths_ids_or_frozen_wording(self):
        source = (ROOT / 'retrieval.py').read_text(encoding='utf-8')
        for banned in ['eval/', 'eval\\', 'questions.txt', 'expected.md', 'kb-0']:
            self.assertNotIn(banned, source)

        def windows(text, size=5):
            words = re.findall(r'[a-z0-9]+', text.lower())
            return {' '.join(words[i:i + size]) for i in range(len(words) - size + 1)}

        frozen = (ROOT / 'eval' / 'questions.txt').read_text(encoding='utf-8').splitlines()
        code = windows(source)
        for question in filter(None, map(str.strip, frozen)):
            with self.subTest(question=question):
                self.assertNotIn(question.lower(), source.lower())
                self.assertEqual(windows(question) & code, set())


if __name__ == '__main__':
    unittest.main()
