"""Minimal OpenAI Responses API adapter behind baseline.call_llm.

Importing this module needs no key, reads no file and opens no connection.
Settings are read only when complete() runs: the process environment first,
then the project .env file. One request per call, finite timeout, no retries.
"""
import os
import sys
from pathlib import Path

try:  # Optional at import time so offline tests run without the SDK installed.
    import openai
except ImportError:
    openai = None

ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / '.env'
MAX_OUTPUT_TOKENS = 220
TIMEOUT_S = 30.0

# One record per attempted provider request. A serial evaluator clears this
# before each answer and reads it afterwards, so a local answer can never
# inherit the previous call's usage.
CALLS = []


class MissingCredentials(RuntimeError):
    """Raised before any request when the key or model is not configured."""


def read_env_file(path):
    """Read KEY=VALUE lines. Blank lines and # comments are ignored."""
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def settings():
    """Return (api_key, model). The process environment wins over .env."""
    values = read_env_file(ENV_PATH) | dict(os.environ)
    missing = [k for k in ('OPENAI_API_KEY', 'OPENAI_MODEL') if not values.get(k, '').strip()]
    if missing:
        raise MissingCredentials(f"Set {' and '.join(missing)} in .env or the environment. No request was sent.")
    return values['OPENAI_API_KEY'].strip(), values['OPENAI_MODEL'].strip()


def complete(system, user):
    """Send one request. Return (answer_text, input_tokens, output_tokens).

    Token counts are None when the provider omits usage, never a guessed 0.
    Exceptions, including timeouts, propagate after being recorded.
    """
    api_key, model = settings()
    if openai is None:
        raise RuntimeError('The openai package is not installed. Run: python -m pip install -r requirements.txt')
    record = dict(requested_model=model, model_id=None, response_id=None, status=None,
                  incomplete_reason=None, input_tokens=None, cached_input_tokens=None,
                  cache_write_tokens=None, output_tokens=None, error=None)
    CALLS.append(record)
    try:
        with openai.OpenAI(api_key=api_key, timeout=TIMEOUT_S, max_retries=0) as client:
            response = client.responses.create(
                model=model, instructions=system, input=user, store=False,
                reasoning={'effort': 'none'}, max_output_tokens=MAX_OUTPUT_TOKENS)
    except Exception as exc:
        record['error'] = type(exc).__name__
        raise
    usage = getattr(response, 'usage', None)
    details = getattr(usage, 'input_tokens_details', None)
    record.update(
        model_id=getattr(response, 'model', None),
        response_id=getattr(response, 'id', None),
        status=getattr(response, 'status', None),
        incomplete_reason=getattr(getattr(response, 'incomplete_details', None), 'reason', None),
        input_tokens=getattr(usage, 'input_tokens', None),
        cached_input_tokens=getattr(details, 'cached_tokens', None),
        cache_write_tokens=getattr(details, 'cache_write_tokens', None),  # billed only on newer models
        output_tokens=getattr(usage, 'output_tokens', None))
    if record['status'] != 'completed':
        print(f"warning: response status {record['status']} ({record['incomplete_reason']})", file=sys.stderr)
    if usage is None:
        print('warning: response has no usage; token counts recorded as None', file=sys.stderr)
    return response.output_text, record['input_tokens'], record['output_tokens']
