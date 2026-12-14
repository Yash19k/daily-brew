"""Offline trace of Brew Buddy's routing and retrieval decisions. Sends nothing. Never an answer score.

python -X utf8 tools/trace.py                  # the 15 frozen questions (diagnostic only)
python -X utf8 tools/trace.py "any question"   # your own questions

tools/probe.py stays unchanged as the Phase 1 "before" diagnostic. This is the "after" view.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import brew


def describe(question, top=4):
    """Return the trace lines for one question."""
    decided = brew.plan(question)
    found, chosen = decided['detected'] or {}, decided['selection']
    lines = [f"  route={decided['route']} evidence={decided['evidence']}"
             f" health={found.get('health', [])} tracking={found.get('tracking', False)}"
             f" order_id={'given' if found.get('order_id') else None}"]
    if decided['factual']:  # only model routes: the exact redacted text that would be sent with the evidence
        lines.append(f"  sent={decided['factual']!r}")
    if chosen:
        lines.append(f"  terms={chosen['query_terms']} products={chosen['entity_terms']}"
                     f" corrections={chosen['corrections']} supported={chosen['supported']}"
                     f" ambiguous_product={chosen['ambiguous_product']}")
        for c in chosen['candidates'][:top]:
            note = f" excluded={c['excluded']}" if c['excluded'] else ''
            lines.append(f"    {c['id']} score={c['score']:.2f} matched={c['matched']} signals={c['signals']}{note}")
    return lines


if __name__ == '__main__':
    questions = sys.argv[1:] or (ROOT / 'eval' / 'questions.txt').read_text(encoding='utf-8').splitlines()
    for number, question in enumerate(questions, 1):
        print(f'{number}. {question}')
        print('\n'.join(describe(question)))
