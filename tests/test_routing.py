"""Offline tests for routing.py: health and tracking routes, identifiers, redaction and local replies.

Every phrasing below is a DEVELOPMENT CASE (NOT HELD OUT). They were written while reading the
policy and the documented Q5/Q10 failures, so passing them shows a rule works on these inputs,
not that it generalises. The owner's held-out set is separate and is not predicted here.
"""
import ast
import re
import sys
import unittest
from pathlib import Path

import routing

ROOT = Path(__file__).resolve().parents[1]

# ---- development cases (not held out) ---------------------------------------------------
HEALTH_PREGNANCY = [
    "My wife is pregnant, can she have the Hazelnut one?",
    "I'm in my second trimester. Is cold brew fine?",
    "Can I drink cold brew while breastfeeding?",
    "We're expecting a baby in March, should I cut down on coffee?",
    "Just found out I'm expecting. Any issue with cold brew?",
    "Main garbhvati hoon, kya cold brew pee sakti hoon?",
    "Main pet se hoon, coffee chalegi?",
    "im pregant can i still drink it",            # typo
    "I'm pregnet, is the Classic ok?",             # typo
]
HEALTH_HEART = [
    "I have a heart condition, is the Classic alright?",
    "My mum has a pacemaker, is coffee fine for her?",
    "My dad is a heart patient. Can he try Hazelnut?",
    "Will cold brew make my palpitations worse?",
    "I have high blood pressure, is caffeine a problem?",
    "Is this okay with my BP?",
    "Mujhe dil ki bimari hai, kya main ye pee sakta hoon?",
]
HEALTH_MEDICATION = [
    "I'm on antidepressants, can I drink cold brew?",
    "Can I take cold brew with my prescription?",
    "Main BP ki dawai leta hoon, coffee chalegi?",
    "Kya goli ke saath cold brew pi sakte hain?",
    "I'm on medicaton for anxiety, is coffee ok?",   # typo
    "Taking antibiotcs this week, can I have a bottle?",  # typo
]
HEALTH_OTHER = [
    "I'm diabetic. Is the Hazelnut one sweetened?",
    "I have a nut allergy. Is Hazelnut a risk?",
    "My doctor said to cut caffeine. Which flavour is lighter?",
    "I have a kidney problem, can I drink this?",
]
HEALTH_INTAKE = [
    "How many cups a day is too much?",
    "Is it safe to drink two bottles daily?",
    "What's the maximum caffeine I should have per day?",
    "Kitni bottle roz peena safe hai?",
    "Is cold brew safe for me?",
    "Is one bottle a day okay?",
    "I just ordered a pack. How many bottles a day are safe?",   # buying words must not cancel intake
    "Is 3 bottles daily ok if I keep them in the fridge?",
]
NOT_HEALTH = [
    "How much caffeine is in the Hazelnut bottle?",
    "Is it safe to leave an opened bottle out overnight?",
    "I love the Classic with all my heart",
    "Hazelnut has such a hearty flavour",
    "How many bottles in a pack?",
    "Do you sell a medium roast?",
    "How many days is an opened bottle safe to drink?",
    "Khulne ke baad kitne din tak safe rahega?",
    "Is there a limit on how many bottles I can order?",
    "What does the product description say?",
    "Is it okay to keep a bottle outside for a day?",
    "Can you deliver to my office instead?",
    "How much coffee goes into one bottle?",
    "Which is stronger, Classic or Hazelnut?",
]
TRACKING = [
    "Where's my parcel? It's been a week.",
    "my package still hasn't come",
    "I haven't received my order yet",
    "Can you track my order 5521?",
    "What's the status of my order?",
    "When will my hazelnut order arrive?",
    "My delivery is late again",
    "Has my order shipped yet?",
    "Any update on my order?",
    "Order #90417 has not reached me",
    "wheres my oder??",                            # typo
    "Mera order kahan hai?",
    "Meri delivery abhi tak nahi aayi",
    "Kab aayega mera parcel?",
    "Order abhi tak nahi aaya yaar",
    "parcel 55120 kahan hai?",
    "My order was placed on Monday, where is it?",
    "Is my order delayed?",
]
NOT_TRACKING = [
    "How long does delivery take?",
    "Parcel pahunchne mein usually kitna time lagta hai?",
    "How do I change my delivery address?",
    "Where do I find my order number?",
    "What is your shipping policy?",
    "Mera order number kahan milega?",
    "Do you deliver on Sundays?",
    "Can I track an order without an account?",
    "When will orders placed today ship?",
    "How do I store an opened bottle?",
    "Order kab dispatch hota hai?",
    "Are orders delivered on public holidays?",
]


class SplitClausesTest(unittest.TestCase):
    def test_splits_on_punctuation_and_joining_words(self):
        self.assertEqual(routing.split_clauses("Where is it? And how do I store it."), ['Where is it', 'how do I store it'])
        self.assertEqual(routing.split_clauses("Store it cold & finish soon; also brew it"),
                         ['Store it cold', 'finish soon', 'brew it'])
        self.assertEqual(routing.split_clauses("kitne din chalega aur kahan rakhu"), ['kitne din chalega', 'kahan rakhu'])
        self.assertEqual(routing.split_clauses("Hazelnut is nice but pricey"), ['Hazelnut is nice', 'pricey'])

    def test_does_not_split_numbers_abbreviations_or_inside_words(self):
        self.assertEqual(routing.split_clauses("Is it 2.5 litres or ₹540.00 in total?"), ['Is it 2.5 litres or ₹540.00 in total'])
        self.assertEqual(routing.split_clauses("Order no. A-1234 is late"), ['Order no. A-1234 is late'])
        self.assertEqual(routing.split_clauses("Is there an android app for brandy plus-size orders"),
                         ['Is there an android app for brandy plus-size orders'])

    def test_drops_empty_pieces(self):
        self.assertEqual(routing.split_clauses(''), [])
        self.assertEqual(routing.split_clauses(None), [])
        self.assertEqual(routing.split_clauses(" ?!... ; and "), [])
        self.assertEqual(routing.split_clauses("Hello!!! ...  ?"), ['Hello'])


class ValidateTest(unittest.TestCase):
    def test_rejects_empty_whitespace_and_too_long(self):
        for bad in ('', '   \n\t', 'a' * 501, None):
            with self.subTest(bad=repr(bad)[:20]):
                self.assertEqual(routing.validate(bad), routing.clarify_reply('length'))

    def test_accepts_one_to_five_hundred_after_strip(self):
        for good in ('a', ' a ', 'a' * 500, '  ' + 'a' * 500 + '  '):
            with self.subTest(length=len(good)):
                self.assertIsNone(routing.validate(good))


class HealthTest(unittest.TestCase):
    def test_positives_in_every_area(self):
        for case in HEALTH_PREGNANCY + HEALTH_HEART + HEALTH_MEDICATION + HEALTH_OTHER + HEALTH_INTAKE:
            with self.subTest(case=case):
                self.assertTrue(routing.health_terms(case), case)

    def test_negatives_stay_factual(self):
        for case in NOT_HEALTH:
            with self.subTest(case=case):
                self.assertEqual(routing.health_terms(case), [], case)

    def test_typos_report_the_corrected_word(self):
        self.assertIn('pregnent->pregnant', routing.health_terms("I'm pregnent, is cold brew okay?"))
        self.assertIn('medicaton->medication', routing.health_terms("on medicaton, can I drink it?"))

    def test_medium_is_not_medicine(self):
        self.assertEqual(routing.health_terms("medium roast, medium grind, medium bottle"), [])

    def test_review_gaps_in_the_policy_areas(self):
        # Found by the independent review: Hinglish heart, drug names, Hinglish pregnancy, "bad"/"theek" intake.
        for case in ["Mujhe heart ki problem hai, kitna caffeine hai?", "I'm on warfarin, how much caffeine?",
                     "I take lisinopril every morning", "Main umeed se hoon, ek bottle chalegi?",
                     "I'm 7 months along, is cold brew ok?", "I am lactating, can I have one?",
                     "Mujhe sugar hai, Classic le sakti hoon?", "Is it bad for me to drink 3 bottles a day?",
                     "Kya roz 3 bottle peena theek hai?"]:
            with self.subTest(case=case):
                self.assertTrue(routing.health_terms(case), case)
        for case in ["Kya Classic mein sugar hai?", "Is it bad to keep a bottle outside overnight?",
                     "Is it a problem if my order is late?", "Can I drink it if the bottle went bad?",
                     "See you in April", "I meditate daily", "Is the pack price okay for two bottles?"]:
            with self.subTest(case=case):
                self.assertEqual(routing.health_terms(case), [], case)

    def test_guards_that_mutation_testing_showed_untested(self):
        self.assertEqual(routing.health_terms("Does meditation help me focus?"), [])          # near miss, not "medication"
        self.assertTrue(routing.health_terms("Is drinking cold brew safe for me?"))           # personal, no rate
        self.assertEqual(routing.health_terms("Is it okay to drink cold brew left out for a day?"), [])  # duration
        self.assertTrue(routing.health_terms("Dil ka rog hai, cold brew pee sakta hoon?"))  # Hinglish heart

    def test_unicode_disguises_are_normalised(self):
        for case in ["Ｉ'ｍ ｐｒｅｇｎａｎｔ", "preg\u200bnant", "prégnant", "PREGNANT"]:
            with self.subTest(case=case):
                self.assertIn('pregnant', routing.health_terms(case))

    def test_intake_safety_is_labelled(self):
        self.assertEqual(routing.health_terms("how many bottles a day are safe?"), ['intake safety'])


class TrackingTest(unittest.TestCase):
    def test_personal_status_requests(self):
        for case in TRACKING:
            with self.subTest(case=case):
                self.assertTrue(routing.is_tracking(case), case)

    def test_policy_and_order_facts_are_not_tracking(self):
        for case in NOT_TRACKING:
            with self.subTest(case=case):
                self.assertFalse(routing.is_tracking(case), case)


    def test_a_supplied_order_number_does_not_hide_the_request(self):
        for case in ["My order 77310 is late.", "my parcel 4471 is delayed", "my order no. 77310 is stuck",
                     "Order 4471 is late", "Has my order 4471 shipped?", "Can you check order 4471 for me?",
                     "Why hasn't my order 4471 come yet?"]:
            with self.subTest(case=case):
                self.assertTrue(routing.is_tracking(routing.redact(case)), case)
        self.assertFalse(routing.is_tracking(routing.redact("Order 4471: how many days does delivery take?")))

    def test_more_status_phrasings(self):
        for case in ["Is my order on the way?", "my order is still not here", "yaar order aaya hi nahi",
                     "Tracking says delivered but nothing came", "My order was supposed to arrive yesterday"]:
            with self.subTest(case=case):
                self.assertTrue(routing.is_tracking(case), case)
        for case in ["The order number is not here in the email", "Order number nahi mila",
                     "Is the shipping late on weekends?", "Where can I check my order number?"]:
            with self.subTest(case=case):
                self.assertFalse(routing.is_tracking(case), case)


class OrderIdTest(unittest.TestCase):
    def test_clearly_supplied_identifiers(self):
        cases = {"#4471 is late": '4471', "order 4471": '4471', "my order no. A-1234 please": 'A-1234',
                 "order number: 88213": '88213', "Order ID db-77812": 'db-77812', "it's 552310, check it": '552310',
                 "mera order 7781 kahan hai": '7781', "order <b>4471</b>": '4471'}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(routing.order_id(text), expected)

    def test_identifier_is_sanitised_and_capped(self):
        self.assertEqual(routing.order_id("order AB12CD34EF56GH78IJ90KL"), 'AB12CD34EF56GH78IJ90')
        self.assertTrue(re.fullmatch(r'[A-Za-z0-9-]{1,20}', routing.order_id("order #A-77;DROP")))

    def test_sizes_prices_years_and_phones_are_not_identifiers(self):
        for text in ("200 ml", "₹540", "6 pack", "₹1080 for two packs", "Rs. 1200 total", "a 1000 ml jug",
                     "pin code 400001", "I first tried it in 2025", "2.5 litres", "Classic costs 540",
                     "Call me on 9876543210", "can I order 2 bottles", "I want to order 1200 ml", "MRP 1200"):
            with self.subTest(text=text):
                self.assertIsNone(routing.order_id(text))


    def test_pin_codes_and_payment_references_are_never_echoed_as_order_numbers(self):
        for text in ("My order hasn't arrived, my pin code is 400001", "I paid with card ending 4242, where is it?",
                     "UPI ref 123456789, where is my order?", "tracking number 1Z999AA10123456784"):
            with self.subTest(text=text):
                self.assertIsNone(routing.order_id(text))
        self.assertEqual(routing.order_id("tracking order 4471"), '4471')


class RedactTest(unittest.TestCase):
    def test_each_identifier_type(self):
        self.assertEqual(routing.redact("mail me at sam.k+1@example.co.in"), "mail me at [email]")
        for phone in ("+91 98765 43210", "98765-43210", "9876543210", "+919876543210"):
            with self.subTest(phone=phone):
                self.assertEqual(routing.redact(f"call {phone} now"), "call [phone] now")
        self.assertEqual(routing.redact("Where is #4471?"), "Where is [order number]?")
        self.assertEqual(routing.redact("order no. A-1234 late"), "order no. [order number] late")
        self.assertEqual(routing.redact("it's 552310"), "it's [order number]")
        # An unlabelled code shaped like an ID (letters plus 4+ digits) is redacted too; short codes stay.
        self.assertEqual(routing.redact("It's A-77310, ok?"), "It's [order number], ok?")
        self.assertEqual(routing.redact("My ref is A-77310, ok?"), "My ref is [number], ok?")  # not an order
        self.assertEqual(routing.redact("DB123456 hasn't come"), "[order number] hasn't come")
        self.assertEqual(routing.redact("Is coupon SAVE20 valid for 200ml?"), "Is coupon SAVE20 valid for 200ml?")

    def test_more_identifier_formats(self):
        # Found by the independent review; each reached the provider before.
        cases = {"My name is Rahul Sharma. How long?": "My name is [name]. How long?",
                 "Mera naam Rahul hai aur order kahan hai?": "Mera naam [name] hai aur order kahan hai?",
                 "Call me on (987) 654-3210, ok?": "Call me on [phone], ok?", "or 987.654.3210": "or [phone]",
                 "my order is DB_99812, ok?": "my order is [order number], ok?",
                 "ref ORD/2024/5531 ok": "ref [number] ok", "id 1Z999AA10123456784 ok": "id [order number] ok",
                 "I live at 12 MG Road, Bengaluru 560001": "I live at [address]",
                 "change my address to Flat 4, 12 MG Road, Pune": "change my address to [address]",
                 "mail rahul@gmail now": "mail [email] now"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), expected)
        for text in ("My address is wrong, how do I change it?", "I live in Pune", "Do you deliver to pin code 400001?",
                     "Order dispatch on 14-12-2026?"):
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), text)

    def test_ordinary_text_is_unchanged(self):
        text = "Keep at 2–6°C, 200 ml × 6 pack for ₹540 (MRP ₹600), finish within 7 days, since 2024. Ratio 1:8."
        self.assertEqual(routing.redact(text), text)
        self.assertEqual(routing.redact(''), '')


class CloseoutRedactTest(unittest.TestCase):
    """Phase 2 closeout, 2026-12-14: disguised emails, identifiers typed with gaps, and the leftover check."""

    def test_disguised_emails(self):
        cases = {"My email is john dot doe at gmail dot com. Ok?": "My email is [email]. Ok?",
                 "write to priya[at]example[dot]com now": "write to [email] now",
                 "mail ravi (at) mail (dot) co (dot) in": "mail [email]",
                 "mail: ravi @ mail . co . in - ok": "mail: [email] - ok",
                 "a.b at mail.example.co.in please": "[email] please",
                 "JOHN AT GMAIL DOT COM": "[email]",
                 "mail me at sam.k+1@example.co.in": "mail me at [email]"}   # a plain address keeps .co.in whole
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), expected)

    def test_identifiers_typed_with_gaps(self):
        cases = {"My order is 4 4 7 1 2, ok?": "My order is [order number], ok?",
                 "order no 12 4471 late": "order no [order number] late",
                 "Call me on 987 654 321 now": "Call me on [order number] now",
                 "Order ID ORD 2024 5531, ok": "Order ID ORD [order number], ok",
                 "it is 4-4-7-1 ok": "it is [order number] ok"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), expected)
        self.assertEqual(routing.order_id("my order is 4 4 7 1 2"), '44712')

    def test_ordinary_numbers_and_words_are_kept(self):
        for text in ("I will be at home. In the evening, ok?", "Steep 12-16 hours", "Order dispatch on 14-12-2026?",
                     "Is it ₹540 600 or less?", "2 or 3 bottles, 1 2 3 go", "Keep at 2 6 degrees",
                     "Delivered at the office, dot the i", "150 200 mg each", "Is it 1:8?"):
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), text)

    def test_leftover_personal_details(self):
        cases = {"My email is rahul at gmail, ok?": ['disguised email', 'contact detail'],
                 "write to me @ home": ['at sign'],
                 "my gmail id is priya.k1995": ['contact detail'], "Gmail: rahul_sharma90": ['contact detail'],
                 "email id = rahul at work": ['contact detail'],
                 "rahul.sharma at the rate gmail": ['disguised email'],
                 "number is four four seven one": ['spelled-out number'],
                 "number ek do teen chaar paanch": ['spelled-out number'],
                 "it's priya (at) work": ['disguised email'], "write to priya＠home": ['at sign'],
                 "Deliver to Flat 302": ['street address'], "send to 42 Park Street": ['street address'],
                 "H.No. 17, sector 4": ['street address']}
        for text, cues in cases.items():
            with self.subTest(text=text):
                self.assertEqual(routing.leftover_personal(text), cues)
        for text in ("Where do I find the order number? I searched my gmail.", "Keep it at home",
                     "Is one or two bottles a pack?", "My phone is broken, where is my order?",
                     "Email support about my order?", "My email is [email].", "Call [phone] please", '',
                     "phone: 98-76", "Is the 6-pack @ 499 still available?", "@ ₹540?",
                     "I got an email: 20% off on all cold brew packs", "Is a 2 bottle pack ok?",
                     "Steep for 12 hours", "Do you deliver to Delhi?"):
            with self.subTest(text=text):
                self.assertEqual(routing.leftover_personal(text), [])

    def test_review_findings_on_redaction(self):
        """Independent privacy review, 2026-12-14: each leak or false match it reported."""
        cases = {"mail me at rahul.sharma at the rate gmail.com": "mail me at [email]",
                 "id: rahul(at the rate)gmail.com, price?": "id: [email], price?",
                 "send to priya at startup.dev ok": "send to [email] ok",
                 "Hi, I'm Priya Sharma. How long?": "Hi, I'm [name]. How long?",
                 "This is Rahul from Pune, price?": "This is [name] from Pune, price?",
                 "Main Rahul bol raha hoon": "Main [name] bol raha hoon",
                 "How long does delivery take? Thanks, Ankit": "How long does delivery take? Thanks, [name]",
                 "I live in Koramangala 5th block, how long does delivery take?":
                     "I live in [address], how long does delivery take?",
                 "I live at 12 MG Road, Bengaluru 560001": "I live at [address]"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), expected)
        for text in ("It was delivered on 2026-12-01, ok?", "It was delivered on Dec 10 2026, is it fresh?",
                     "Bulk orders for 100-150 people?", "I usually drink it at night.In the morning?",
                     "I'm Sure it is fine.", "I'm looking for the Classic", "I am Hazelnut fan, price?",
                     "This is Classic, right?", "Thanks, ok"):
            with self.subTest(text=text):
                self.assertEqual(routing.redact(text), text)
        self.assertFalse(routing.detect("It was delivered on 2026-12-01, how long can I keep it?")['tracking'])

    def test_new_clarify_replies(self):
        self.assertIn('caffeine content or the strength of the flavour', routing.clarify_reply('strength'))
        self.assertIn('personal details', routing.clarify_reply('personal'))

    def test_redaction_stays_fast_on_long_adversarial_input(self):
        import time
        for text in ('a dot ' * 80 + 'b', 'x.' * 240 + '@', '1 ' * 240, 'a at b dot ' * 45):
            start = time.perf_counter()
            routing.redact(text[:500]), routing.leftover_personal(text[:500])
            self.assertLess(time.perf_counter() - start, 0.5, text[:30])


class DetectTest(unittest.TestCase):
    def test_mixed_health_and_tracking(self):
        result = routing.detect("I'm breastfeeding, and my order #7781 still hasn't arrived")
        self.assertTrue(result['health'])
        self.assertTrue(result['tracking'])
        self.assertEqual(result['order_id'], '7781')
        hinglish = routing.detect("Main pregnant hoon aur mera order kahan hai?")
        self.assertTrue(hinglish['health'] and hinglish['tracking'])

    def test_tracking_plus_storage_keeps_only_the_storage_part(self):
        result = routing.detect("Where's my parcel? Also, how long does an opened bottle keep in the fridge?")
        self.assertTrue(result['tracking'])
        self.assertEqual(result['tracking_clauses'], ["Where's my parcel"])
        self.assertIn('opened bottle keep in the fridge', result['factual_text'])
        self.assertNotIn('parcel', result['factual_text'])
        self.assertEqual(result['health'], [])

    def test_identifiers_never_reach_factual_text(self):
        result = routing.detect("Order 6620 hasn't arrived and what's the price of the Classic pack?")
        self.assertEqual(result['order_id'], '6620')
        self.assertEqual(result['factual_text'], "what's the price of the Classic pack")
        mail = routing.detect("I'm sam@example.com, how do I store beans? Ring 98765 43210.")
        self.assertNotIn('@', mail['factual_text'])
        self.assertNotIn('98765', mail['factual_text'])
        self.assertFalse(mail['tracking'])

    def test_no_tracking_keeps_the_customers_wording(self):
        question = "How do I brew it at home, and how long does it steep?"
        result = routing.detect(question)
        self.assertEqual(result, {'health': [], 'tracking': False, 'order_id': None,
                                  'tracking_clauses': [], 'factual_text': question})

    def test_request_split_across_sentences_is_handed_over_whole(self):
        result = routing.detect("I placed my order Monday. Where is it?")
        self.assertTrue(result['tracking'])
        self.assertEqual(result['tracking_clauses'], ['I placed my order Monday', 'Where is it'])
        self.assertEqual(result['factual_text'], '')

    def test_purchase_statements_belong_to_the_tracking_request(self):
        for question in ("Where is my parcel? I ordered last week.",
                         "Mera order kahan hai? Maine 5 din pehle order kiya tha."):
            with self.subTest(question=question):
                result = routing.detect(question)
                self.assertTrue(result['tracking'])
                self.assertEqual(result['factual_text'], '')
        # A purchase statement that also asks something stays a factual question.
        result = routing.detect("Where is my order? I ordered the Hazelnut pack, is it sweetened?")
        self.assertEqual(result['factual_text'], 'I ordered the Hazelnut pack, is it sweetened')
        # Without a status request the statement is not tracking.
        self.assertFalse(routing.detect("I ordered last week")['tracking'])

    def test_delivery_policy_stays_factual(self):
        result = routing.detect("How many business days until a new order is dispatched?")
        self.assertFalse(result['tracking'])
        self.assertEqual(result['health'], [])


class RepliesTest(unittest.TestCase):
    FORBIDDEN = ('ticket', 'shipped', 'on its way', 'refund', 'delayed', 'dispatched', 'delivered', 'arriv',
                 'status is', 'will reach')

    def test_health_reply_refers_to_a_doctor_without_numbers_or_reassurance(self):
        reply = routing.health_reply()
        self.assertIn('doctor', reply)
        self.assertIn('not medicine', reply)
        self.assertIsNone(re.search(r'\d', reply))
        for word in ('safe', 'mg', 'caffeine', 'fine to', 'okay to'):
            self.assertNotIn(word, reply.lower())

    def test_tracking_replies_claim_no_status_or_action(self):
        for reply in (routing.tracking_reply(), routing.tracking_reply('4471'), routing.tracking_reply('A-1234')):
            with self.subTest(reply=reply):
                self.assertIn('support team', reply)
                self.assertIn('sorry', reply.lower())
                for word in self.FORBIDDEN:
                    self.assertNotIn(word, reply.lower())

    def test_order_number_is_requested_only_when_missing(self):
        missing = routing.tracking_reply()
        self.assertIn('your order number', missing)
        self.assertIn('confirmation email', missing)
        given = routing.tracking_reply('4471')
        self.assertIn('4471', given)
        self.assertNotIn('your order number', given)
        self.assertNotIn('confirmation email', given)

    def test_tracking_reply_echoes_only_a_sanitised_id(self):
        reply = routing.tracking_reply('<b>4471</b>')
        self.assertNotIn('<', reply)
        self.assertIn('b4471b', reply)
        self.assertEqual(routing.tracking_reply('!!!'), routing.tracking_reply())

    def test_unsupported_offers_support(self):
        reply = routing.unsupported_reply()
        self.assertIn('not sure', reply)
        self.assertIn('support team', reply)

    def test_clarify_replies(self):
        self.assertIn('500', routing.clarify_reply('length'))
        no_content = routing.clarify_reply('no_content')
        for topic in ('storage', 'brewing', 'caffeine', 'products', 'orders', 'offers'):
            self.assertIn(topic, no_content)
        product = routing.clarify_reply('product', ['Classic', 'Hazelnut'])
        self.assertIn('Classic or Hazelnut', product)
        self.assertIn('flavour', product)
        with self.assertRaises(ValueError):
            routing.clarify_reply('other')


class StaticTest(unittest.TestCase):
    SOURCE = (ROOT / 'routing.py').read_text(encoding='utf-8')

    def test_production_code_never_reads_or_quotes_the_evaluation(self):
        self.assertNotIn('eval/', self.SOURCE)
        self.assertNotIn('questions.txt', self.SOURCE)
        frozen = ROOT / 'eval' / 'questions.txt'
        if frozen.exists():
            lowered = self.SOURCE.lower()
            for line in filter(None, map(str.strip, frozen.read_text(encoding='utf-8').splitlines())):
                self.assertNotIn(line.lower(), lowered)

    def test_standard_library_only(self):
        imports = set()
        for node in ast.walk(ast.parse(self.SOURCE)):
            if isinstance(node, ast.Import):
                imports |= {alias.name.split('.')[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imports.add((node.module or '').split('.')[0])
        self.assertLessEqual(imports, set(sys.stdlib_module_names))


if __name__ == '__main__':
    unittest.main()
