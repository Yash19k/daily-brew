"""Owner-run smoke check for the baseline provider path.

python -X utf8 tools/smoke.py         offline: settings and a worst-case spend estimate, no request
python -X utf8 tools/smoke.py --live  one request through baseline.answer, then the usage trace

PROVIDER picks the adapter (provider.py). With PROVIDER=gemini and FREE_TIER_NO_BILLING=yes, the owner's
statement that the Gemini project has no billing account, the billable worst case is 0 (ADR-054); the
published-price worst case is still printed as a theoretical figure.
"""
import argparse
import json
import os
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import baseline, provider

QUESTION = 'Which cold brew flavours do you sell?'  # deliberately not one of the 15 frozen questions
# 1 smoke + 15 starter baseline + 30 paired run + 30 to repeat one whole paired run + 4 for the demo and stray failures.
PLANNED_CALLS = 80
FRAMING_TOKENS = 200  # allowance for message framing and a frozen question longer than QUESTION
NUMBERS = ('INPUT_USD_PER_MILLION', 'OUTPUT_USD_PER_MILLION', 'USD_TO_INR', 'BUDGET_INR')
NEEDED = NUMBERS + ('PRICE_DATE', 'PRICE_SOURCE', 'FX_DATE', 'FX_SOURCE')
# The SDK also reads these from the process environment only. Report them, never their values.
SDK_OVERRIDES = ('OPENAI_BASE_URL', 'OPENAI_ORG_ID', 'OPENAI_PROJECT_ID', 'OPENAI_CUSTOM_HEADERS')
ATTESTATION = 'FREE_TIER_NO_BILLING'  # set only by the owner, after checking Cloud Billing; only 'yes' counts


def free_tier(values):
    """True only for PROVIDER=gemini with FREE_TIER_NO_BILLING=yes. OpenAI has no free tier."""
    try:
        name = provider.provider_name(values)
    except provider.MissingCredentials:
        return False
    return name == 'gemini' and str(values.get(ATTESTATION, '')).strip().lower() == 'yes'


def input_bound(prompt_bytes):
    """Upper bound on input tokens: a BPE token always covers at least one UTF-8 byte."""
    return prompt_bytes + FRAMING_TOKENS


def positive(text):
    """Decimal(text) if it is a finite number above zero, else None."""
    try:
        number = Decimal(text)
    except InvalidOperation:
        return None
    return number if number.is_finite() and number > 0 else None


def invalid(values, names):
    """Names whose value is not a finite number above zero. BUDGET_INR=0 is valid only on the free tier (ADR-054)."""
    return [k for k in names if positive(values[k]) is None
            and not (k == 'BUDGET_INR' and free_tier(values) and str(values[k]).strip() in ('0', '0.0', '0.00'))]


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
    from_file = provider.read_env_file(provider.ENV_PATH)
    values = from_file | dict(os.environ)  # same precedence as provider.settings()

    def setting(key, shown):
        """'NOT SET', or what to show plus where it came from. A key in the environment beats .env."""
        if not values.get(key, '').strip():
            return 'NOT SET'
        return f"{shown} from {'environment' if key in os.environ else '.env'}"

    prompt = baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb()) + QUESTION
    prompt_bytes = len(prompt.encode('utf-8'))
    try:
        name = provider.provider_name(values)
    except provider.MissingCredentials as exc:
        sys.exit(str(exc))
    key_name, model_name = provider.PROVIDERS[name]
    print(f"model={setting(model_name, values.get(model_name))}; key={setting(key_name, 'set')}")
    print(f'provider={name}')
    overrides = [k for k in SDK_OVERRIDES if os.environ.get(k)] if name == 'openai' else []
    if overrides:
        print('WARNING: the SDK will also use ' + ', '.join(overrides) + ' from the environment. '
              'Unset them unless intended.')
    if name == 'gemini':
        print(f'settings: generateContent max_output_tokens={provider.MAX_OUTPUT_TOKENS} thinking=model default '
              f'(not sent) temperature=not sent timeout_s={provider.TIMEOUT_S} (per socket operation; not a total) '
              'retries=0 redirects=refused')
    else:
        print(f'settings: store=False reasoning=none max_output_tokens={provider.MAX_OUTPUT_TOKENS} '
              f'timeout_s={provider.TIMEOUT_S} (each of connect, read, write, pool; not a total) retries=0')
    print(f"KB files in prompt={len(list((ROOT / 'kb').glob('*')))} prompt_bytes={prompt_bytes} "
          f'input_token_bound={input_bound(prompt_bytes)}')
    missing = [k for k in NEEDED if not values.get(k, '').strip()]
    if missing:
        print('Spend estimate unavailable. Missing: ' + ', '.join(missing))
        if live:
            sys.exit('Live call blocked until prices, FX, their sources and budget are set.')
        return
    bad = invalid(values, NUMBERS)
    if bad:
        sys.exit('Spend estimate blocked: ' + ', '.join(bad) + ' must each be a finite number above zero.')
    total = worst_case_inr(prompt_bytes, values)
    budget = Decimal(values['BUDGET_INR'])
    print(f"worst case INR: {worst_case_inr(prompt_bytes, values, 1):.4f} per call, {total:.2f} for "
          f"{PLANNED_CALLS} planned calls, budget {budget}")
    if free_tier(values):
        print(f'billable worst case INR: 0 ({ATTESTATION}=yes: no billing account, so the free tier refuses rather '
              'than bills). The figure above is theoretical, at published prices.')
        total = Decimal(0)
    elif values.get(ATTESTATION, '').strip():
        print(f'{ATTESTATION} ignored: it applies only to PROVIDER=gemini')
    print(f"prices {values['PRICE_DATE']} ({values['PRICE_SOURCE']}), FX {values['FX_DATE']} ({values['FX_SOURCE']})")
    if not live:
        print('No request sent. Add --live to send one request.')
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
