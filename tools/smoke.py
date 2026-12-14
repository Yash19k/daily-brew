"""Owner-run smoke check for the baseline provider path.

python -X utf8 tools/smoke.py         offline: settings and a worst-case spend estimate, no request
python -X utf8 tools/smoke.py --live  one paid request through baseline.answer, then the usage trace
"""
import argparse
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import baseline, provider

QUESTION = 'Which cold brew flavours do you sell?'  # deliberately not one of the 15 frozen questions
# 1 smoke + 15 starter baseline + 30 paired run + 14 allowance for failed calls, repeats and the demo.
PLANNED_CALLS = 60
FRAMING_TOKENS = 200  # generous allowance for message framing on top of the prompt bytes
NEEDED = ('INPUT_USD_PER_MILLION', 'OUTPUT_USD_PER_MILLION', 'USD_TO_INR', 'PRICE_DATE', 'FX_DATE', 'BUDGET_INR')


def input_bound(prompt_bytes):
    """Upper bound on input tokens: a BPE token always covers at least one UTF-8 byte."""
    return prompt_bytes + FRAMING_TOKENS


def worst_case_inr(prompt_bytes, values, calls=PLANNED_CALLS):
    """INR if every call sends the full prompt, hits the output cap and gets no cache discount."""
    per_call_usd = (input_bound(prompt_bytes) * Decimal(values['INPUT_USD_PER_MILLION'])
                    + provider.MAX_OUTPUT_TOKENS * Decimal(values['OUTPUT_USD_PER_MILLION'])) / 1_000_000
    return per_call_usd * Decimal(values['USD_TO_INR']) * calls


def main(argv=None):
    parser = argparse.ArgumentParser(description='Baseline provider smoke check.')
    parser.add_argument('--live', action='store_true', help='send one paid request')
    live = parser.parse_args(argv).live
    os.chdir(ROOT)  # baseline.load_kb reads the cwd-relative kb/ folder
    values = provider.read_env_file(provider.ENV_PATH) | dict(os.environ)
    prompt = baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb()) + QUESTION
    prompt_bytes = len(prompt.encode('utf-8'))
    print(f"model={values.get('OPENAI_MODEL') or 'NOT SET'} key={'set' if values.get('OPENAI_API_KEY') else 'NOT SET'}")
    print(f'settings: store=False reasoning=none max_output_tokens={provider.MAX_OUTPUT_TOKENS} '
          f'timeout_s={provider.TIMEOUT_S} retries=0')
    print(f"KB files in prompt={len(list((ROOT / 'kb').glob('*.json')))} prompt_bytes={prompt_bytes} "
          f'input_token_bound={input_bound(prompt_bytes)}')
    missing = [k for k in NEEDED if not values.get(k, '').strip()]
    if missing:
        print('Spend estimate unavailable. Missing: ' + ', '.join(missing))
        if live:
            sys.exit('Live call blocked until prices, FX and budget are set.')
        return
    total = worst_case_inr(prompt_bytes, values)
    budget = Decimal(values['BUDGET_INR'])
    print(f"worst case INR: {worst_case_inr(prompt_bytes, values, 1):.4f} per call, {total:.2f} for "
          f"{PLANNED_CALLS} planned calls, budget {budget} (prices {values['PRICE_DATE']}, FX {values['FX_DATE']})")
    if not live:
        print('No request sent. Add --live to send one paid request.')
        return
    if total > budget:
        sys.exit('Live call blocked: worst case exceeds BUDGET_INR.')
    result = baseline.answer(QUESTION)
    trace = provider.CALLS[-1]
    print('LIVE RESULT (real provider response):')
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps(trace, indent=2, ensure_ascii=False))
    if trace['input_tokens'] is None or trace['input_tokens'] > input_bound(prompt_bytes):
        print('WARNING: input tokens missing or above the bound. Do not spend more until this is explained.')


if __name__ == '__main__':
    main()
