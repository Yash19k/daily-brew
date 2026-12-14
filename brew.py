"""Brew Buddy, the optimized assistant: local rules first, then only the selected KB entries go to the model.

plan(question) decides the route and evidence offline and never calls the provider.
answer(question) is plan() plus at most one model call through baseline.call_llm, so both
arms share the same adapter, prompt template and settings.

Production code: never reads the evaluation files. Personal identifiers never reach the provider.
"""
from pathlib import Path

import baseline
import retrieval
import routing

ROOT = Path(__file__).resolve().parent
LOCAL_ROUTES = ('health', 'tracking', 'health_tracking', 'clarify', 'unsupported')  # tools/report.py's list


def plan(question, root=ROOT):
    """Return {'route', 'reply', 'evidence', 'factual', 'kb', 'detected', 'selection'} without calling a model.

    For local routes, reply is the whole answer. For model routes, reply is the tracking
    handoff to put before the model's answer ('' when there is none), kb is the selected
    raw entries and factual is the redacted text sent to the model.
    """
    result = dict(route=None, reply='', evidence=[], factual='', kb='', detected=None, selection=None)
    problem = routing.validate(question)
    if problem:
        return result | dict(route='clarify', reply=problem)
    question = question.strip()  # validated after stripping, so padding must never reach the model either
    found = result['detected'] = routing.detect(question)
    handoff = routing.tracking_reply(found['order_id']) if found['tracking'] else ''
    if found['health']:  # priority over everything, even with a factual question mixed in
        if found['tracking']:
            return result | dict(route='health_tracking', reply=routing.health_reply() + '\n\n' + handoff)
        return result | dict(route='health', reply=routing.health_reply())
    # Without tracking, the model gets the whole question (redacted); with tracking, only the other clauses.
    factual = found['factual_text'] if found['tracking'] else routing.redact(question)
    entries, products = retrieval.load_entries(root), retrieval.products(root)
    chosen = result['selection'] = retrieval.select(factual, entries, products, clauses=routing.split_clauses(factual))
    if not (chosen['has_content'] and chosen['supported'] and chosen['evidence']):
        if found['tracking']:
            return result | dict(route='tracking', reply=handoff)
        if not chosen['has_content']:
            return result | dict(route='clarify', reply=routing.clarify_reply('no_content'))
        return result | dict(route='unsupported', reply=routing.unsupported_reply())
    # Local replies instead of a model call: an unclear product or strength, or personal details that
    # redaction could not confidently remove (those must never leave this machine).
    ask = None
    if chosen['ambiguous_product']:
        ask = routing.clarify_reply('product', [p['flavour'] for p in products])
    elif chosen['ambiguous_strength']:
        ask = routing.clarify_reply('strength')
    elif routing.leftover_personal(factual):
        ask = routing.clarify_reply('personal')
    if ask:
        if found['tracking']:
            return result | dict(route='tracking', reply=handoff + '\n\n' + ask)
        return result | dict(route='clarify', reply=ask)
    raw = {e['id']: e['raw'] for e in entries}
    kb = ''.join(raw[i] + '\n' for i in chosen['evidence'])  # the same layout as baseline.load_kb
    route = 'tracking_retrieval' if found['tracking'] else 'retrieval'
    return result | dict(route=route, reply=handoff, evidence=list(chosen['evidence']), factual=factual, kb=kb)


def answer(question, root=ROOT):
    """Answer like baseline.answer, plus route, retrieved_ids and provider_calls.

    Local routes cost no tokens and make no provider call. The evaluator reads the returned
    model ID and cached tokens from provider.CALLS.
    """
    decided = plan(question, root)
    row = dict(question=question, answer=decided['reply'], route=decided['route'], retrieved_ids=[],
               input_tokens=0, output_tokens=0, provider_calls=0)
    if decided['route'] in LOCAL_ROUTES:
        return row
    text, tokens_in, tokens_out = baseline.call_llm(baseline.SYSTEM_PROMPT.format(kb=decided['kb']),
                                                    decided['factual'])
    reply = decided['reply'] + '\n\n' + text if decided['reply'] else text
    return row | dict(answer=reply, retrieved_ids=decided['evidence'], input_tokens=tokens_in,
                      output_tokens=tokens_out, provider_calls=1)
