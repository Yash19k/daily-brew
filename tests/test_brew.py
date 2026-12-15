"""Offline tests for brew.py's orchestration: which route, what reaches the model, and what never does.

Routing and retrieval rules have their own tests (test_routing.py, test_retrieval.py). Black-box
regression cases live in test_regression.py. Every response here is a local fake; the network is blocked.
"""
import contextlib, io, json, os, re, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

from tests import test_provider  # installs the network guard and supplies the fakes
from tests.test_provider import FakeOpenAIModule, OfflineTest, fake_response, fake_usage
import baseline, brew, provider, retrieval, routing

ROOT = Path(__file__).resolve().parents[1]


def setUpModule():
    """Point the provider at a missing .env, so no test here can read the owner's real settings."""
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    patcher = mock.patch.object(provider, 'ENV_PATH', Path(tmp.name) / 'absent.env')
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)

KEYS = {'question', 'answer', 'route', 'retrieved_ids', 'input_tokens', 'output_tokens', 'provider_calls'}
# Development cases (not held out). Each is chosen for the route it must take, not for its answer.
LOCAL = {
    'health': ["I'm expecting a baby, how many bottles can I have each day?",
               'Is the Hazelnut one okay with my blood pressure tablets? Also what does it cost?'],
    'tracking': ['Where is my parcel? I ordered last week.', 'Track my order #58213 please'],
    'health_tracking': ["I'm pregnant and my order still hasn't arrived, where is it?"],
    'unsupported': ['Which football team won the league last season?'],
    'clarify': ['', '   ', 'x' * 501, 'hello!'],
}
FACTUAL = ['How long does an opened bottle stay good in the fridge?', 'How much is the Classic six pack?']
IDENTIFIERS = ['58213', 'A-77310', 'buyer@example.invalid', '+91 98765 43210']


class BrewTest(OfflineTest):
    def run_answer(self, question):
        with contextlib.redirect_stderr(io.StringIO()):
            return brew.answer(question)

    def test_local_routes_never_build_a_client_or_spend_tokens(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        for route, questions in LOCAL.items():
            for question in questions:
                with self.subTest(route=route, question=question[:40]):
                    row = self.run_answer(question)
                    self.assertEqual(set(row), KEYS)
                    self.assertEqual((row['route'], row['input_tokens'], row['output_tokens'], row['provider_calls'],
                                      row['retrieved_ids']), (route, 0, 0, 0, []))
                    self.assertTrue(row['answer'].strip())
                    self.assertEqual(row['question'], question)
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS), ([], [], []))

    def test_the_real_env_file_is_never_read(self):
        self.fake_sdk(fake_response(fake_usage()))
        real, read = provider.read_env_file, []
        with mock.patch.object(provider, 'read_env_file', lambda path: read.append(Path(path)) or real(path)):
            self.run_answer(FACTUAL[0])
        self.assertTrue(read)  # the model route does consult settings, so an empty list would prove nothing
        self.assertNotIn(ROOT / '.env', read)

    def test_model_route_sends_only_the_selected_entries_in_the_baseline_template(self):
        entries = {e['id']: e['raw'] for e in retrieval.load_entries()}
        for question in FACTUAL:
            with self.subTest(question=question):
                sdk = self.fake_sdk(fake_response(fake_usage(input_tokens=300, output_tokens=30)))
                row = self.run_answer(question)
                self.assertEqual((row['route'], row['provider_calls'], row['input_tokens'], row['output_tokens']),
                                 ('retrieval', 1, 300, 30))
                self.assertTrue(1 <= len(row['retrieved_ids']) <= 3, row['retrieved_ids'])
                self.assertEqual(len(sdk.requests), 1)
                sent = sdk.requests[0]
                kb = ''.join(entries[i] + '\n' for i in row['retrieved_ids'])
                self.assertEqual(sent['instructions'], baseline.SYSTEM_PROMPT.format(kb=kb))
                for entry_id, raw in entries.items():  # selected entries once, all others never
                    self.assertEqual(sent['instructions'].count(raw), int(entry_id in row['retrieved_ids']), entry_id)
                self.assertEqual(sent['input'], question)
                self.assertEqual(row['answer'], 'fake answer')

    def test_tracking_with_a_factual_part_hands_off_first_and_hides_the_order_number(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        row = self.run_answer('Where is my order 58213? Also, how should I store an opened bottle?')
        self.assertEqual((row['route'], row['provider_calls']), ('tracking_retrieval', 1))
        handoff, model_text = row['answer'].split('\n\n', 1)
        self.assertIn('58213', handoff)  # echoed locally, never sent
        self.assertEqual(model_text, 'fake answer')
        self.assertNotIn('58213', json.dumps(sdk.requests))
        self.assertNotIn('where is my order', sdk.requests[0]['input'].lower())

    def test_personal_identifiers_never_reach_the_provider(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        for identifier in IDENTIFIERS:
            for question in (f'My email is {identifier}, how should I store an opened bottle?',
                             f'Order {identifier}: how many days does delivery take?'):
                with self.subTest(question=question):
                    self.run_answer(question)
        self.assertTrue(sdk.requests)
        sent = json.dumps(sdk.requests)
        self.assertEqual([i for i in IDENTIFIERS if i in sent or i.replace(' ', '') in sent], [])

    def test_health_has_priority_over_every_other_need(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        for question in ('I take heart medication. How much caffeine is in one bottle?',
                         "I'm pregnant. Where is my order and what's the Classic price?"):
            with self.subTest(question=question):
                row = self.run_answer(question)
                self.assertIn(row['route'], ('health', 'health_tracking'))
                self.assertIsNone(re.search(r'\d', row['answer'].split('\n\n')[0]))  # no amount in the referral
        self.assertEqual(sdk.requests, [])

    def test_health_with_tracking_keeps_both_replies(self):
        row = self.run_answer("I'm pregnant and my order 4471 still hasn't arrived")
        self.assertEqual(row['route'], 'health_tracking')
        self.assertEqual(row['answer'], routing.health_reply() + '\n\n' + routing.tracking_reply('4471'))

    def test_each_part_of_a_two_part_question_gets_its_own_entry(self):
        question = 'How long does an opened bottle last in the fridge, and where do I enter a promo code?'
        evidence = brew.plan(question)['evidence']
        texts = {e['id']: e['text'] for e in retrieval.load_entries()}
        self.assertTrue(any('2–6°C' in texts[i] for i in evidence), evidence)
        self.assertTrue(any('discount code' in texts[i] for i in evidence), evidence)  # only with per-clause reservation

    def test_plan_is_offline_and_answer_follows_it(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        decided = brew.plan(FACTUAL[0])
        self.assertEqual((sdk.client_kwargs, sdk.requests), ([], []))
        self.assertEqual(decided['route'], 'retrieval')
        self.assertEqual(self.run_answer(FACTUAL[0])['retrieved_ids'], decided['evidence'])

    def test_padding_never_reaches_the_model(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        row = self.run_answer(' ' * 2000 + FACTUAL[0] + '\n' * 600)  # under 500 characters only once stripped
        self.assertEqual(row['route'], 'retrieval')
        self.assertEqual(sdk.requests[0]['input'], FACTUAL[0])

    def test_brew_never_opens_eval_files(self):
        self.fake_sdk(fake_response(fake_usage()))
        opened, recording = [], [True]
        def watch(event, args):
            if recording[0] and event == 'open' and isinstance(args[0], (str, Path)):
                opened.append(Path(args[0]).as_posix())
        sys.addaudithook(watch)  # audit hooks cannot be removed, so this one is switched off below
        try:
            for question in [*FACTUAL, *LOCAL['tracking'], *LOCAL['unsupported']]:
                self.run_answer(question)
        finally:
            recording[0] = False
        self.assertTrue(any(p.endswith('.json') for p in opened))  # the hook really saw the KB reads
        self.assertEqual([p for p in opened if '/eval/' in p or p.startswith('eval/')], [])
        source = (ROOT / 'brew.py').read_text(encoding='utf-8')
        self.assertNotIn('eval/', source)
        self.assertNotIn('questions.txt', source)


if __name__ == '__main__':
    unittest.main()
