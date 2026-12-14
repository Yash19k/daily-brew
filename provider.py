"""Minimal OpenAI Responses API adapter behind baseline.call_llm.

Importing this module needs no key, reads no file and opens no connection.
Settings are read only when complete() runs: the process environment first,
then the project .env file. One request per call, finite timeout, no retries.
Every attempted request prints one 'provider-call {json}' line to stderr, so a
run whose caller discards CALLS (baseline.py) still keeps the returned model ID.
"""
import json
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


class ProviderError(RuntimeError):
    """Raised when a response arrives without a usable answer (failed status or empty text)."""


def read_env_file(path):
    """Read KEY=VALUE lines. Skips blanks and # comments; accepts an 'export ' prefix.

    A value in matching quotes is taken literally. An unquoted value ends at ' #'.
    An unmatched quote is kept, so a broken line fails visibly instead of being repaired.
    """
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key, value = key.strip().removeprefix('export ').strip(), value.strip()
        if value[:1] in ('"', "'") and value.count(value[0]) >= 2:
            value = value[1:value.index(value[0], 1)]
        else:
            value = value.split(' #', 1)[0].strip()
        values[key] = value
    return values


def settings():
    """Return (api_key, model). The process environment wins over .env."""
    values = read_env_file(ENV_PATH) | dict(os.environ)
    missing = [k for k in ('OPENAI_API_KEY', 'OPENAI_MODEL') if not values.get(k, '').strip()]
    if missing:
        raise MissingCredentials(f"Set {' and '.join(missing)} in .env or the environment. No request was sent.")
    return values['OPENAI_API_KEY'].strip(), values['OPENAI_MODEL'].strip()


def client(api_key):
    """A client with the fixed settings: finite timeout, no SDK retries."""
    if openai is None:
        raise RuntimeError('The openai package is not installed. Run: python -m pip install -r requirements.txt')
    return openai.OpenAI(api_key=api_key, timeout=TIMEOUT_S, max_retries=0)


def warm_up():
    """Build and close one client without sending a request, and record nothing.

    The first client in a process pays one-time SDK setup (about 0.1-0.3 s offline).
    The paired evaluator calls this before timing, so neither arm pays it.
    """
    with client(settings()[0]) as warm:
        _ = warm.responses  # loads the Responses resource; no request is sent


def complete(system, user):
    """Send one request. Return (answer_text, input_tokens, output_tokens).

    Token counts are None when the provider omits usage, never a guessed 0.
    An 'incomplete' answer is returned with a warning. Any other status except
    'completed', or empty text, raises ProviderError. Every exception, including
    a timeout, is recorded in CALLS and the trace line before it propagates.
    """
    api_key, model = settings()
    sdk_client = client(api_key)  # raises before recording if the SDK is missing
    record = dict(requested_model=model, model_id=None, response_id=None, status=None,
                  incomplete_reason=None, input_tokens=None, cached_input_tokens=None,
                  cache_write_tokens=None, output_tokens=None, error=None)
    CALLS.append(record)
    try:
        with sdk_client:
            response = sdk_client.responses.create(
                model=model, instructions=system, input=user, store=False,
                reasoning={'effort': 'none'}, max_output_tokens=MAX_OUTPUT_TOKENS)
        usage = getattr(response, 'usage', None)
        details = getattr(usage, 'input_tokens_details', None)
        record.update(
            model_id=getattr(response, 'model', None),
            response_id=getattr(response, 'id', None),
            status=getattr(response, 'status', None),
            incomplete_reason=getattr(getattr(response, 'incomplete_details', None), 'reason', None),
            input_tokens=getattr(usage, 'input_tokens', None),
            cached_input_tokens=getattr(details, 'cached_tokens', None),
            cache_write_tokens=getattr(details, 'cache_write_tokens', None),  # recorded as returned, not priced
            output_tokens=getattr(usage, 'output_tokens', None))
        text = response.output_text
        if record['status'] not in ('completed', 'incomplete') or not text:
            raise ProviderError(f"no usable answer: status {record['status']}, {len(text or '')} characters")
    except Exception as exc:
        record['error'] = type(exc).__name__
        raise
    finally:
        print('provider-call ' + json.dumps(record), file=sys.stderr)
    if record['status'] == 'incomplete':
        print(f"warning: response incomplete ({record['incomplete_reason']})", file=sys.stderr)
    if usage is None:
        print('warning: response has no usage; token counts recorded as None', file=sys.stderr)
    return text, record['input_tokens'], record['output_tokens']
