"""Minimal provider adapters behind baseline.call_llm: OpenAI Responses API or Gemini generateContent.

PROVIDER (environment or .env) picks one: 'openai' (the default, unchanged) or 'gemini' (the owner's
free-tier choice, DECISIONS.md ADR-053). Both arms call baseline.call_llm, so they always switch together.
Importing this module needs no key, reads no file and opens no connection.
Settings are read only when complete() runs: the process environment first,
then the project .env file. One request per call, finite timeout, no retries.
Every attempted request prints one 'provider-call {json}' line to stderr, so a
run whose caller discards CALLS (baseline.py) still keeps the returned model ID.
"""
import json
import os
import ssl
import sys
import urllib.request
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

# Credential and model setting names per provider.
PROVIDERS = {'openai': ('OPENAI_API_KEY', 'OPENAI_MODEL'), 'gemini': ('GEMINI_API_KEY', 'GEMINI_MODEL')}
GEMINI_URL = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
_TLS = []  # one TLS context per process, built by warm_up() so no timed arm pays for it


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


def env_values():
    """Every setting, with the process environment winning over .env."""
    return read_env_file(ENV_PATH) | dict(os.environ)


def provider_name(values=None):
    """'openai' or 'gemini' from PROVIDER; unset means 'openai'. Anything else is refused before any request."""
    values = env_values() if values is None else values
    name = str(values.get('PROVIDER', '')).strip().lower() or 'openai'
    if name not in PROVIDERS:
        raise MissingCredentials(f"PROVIDER must be one of {', '.join(PROVIDERS)}, not {name!r}. No request was sent.")
    return name


def settings(values=None):
    """Return (api_key, model) for the chosen provider. The process environment wins over .env."""
    values = env_values() if values is None else values
    keys = PROVIDERS[provider_name(values)]
    missing = [k for k in keys if not str(values.get(k, '')).strip()]
    if missing:
        raise MissingCredentials(f"Set {' and '.join(missing)} in .env or the environment. No request was sent.")
    return tuple(values[k].strip() for k in keys)


def client(api_key):
    """A client with the fixed settings: finite timeout, no SDK retries."""
    if openai is None:
        raise RuntimeError('The openai package is not installed. Run: python -m pip install -r requirements.txt')
    return openai.OpenAI(api_key=api_key, timeout=TIMEOUT_S, max_retries=0)


def tls_context():
    if not _TLS:
        _TLS.append(ssl.create_default_context())
    return _TLS[0]


def warm_up():
    """Do the one-time client setup without sending a request, and record nothing.

    The first client in a process pays one-time SDK setup (about 0.1-0.3 s offline); for Gemini
    that is loading the system certificates. The paired evaluator calls this before timing, so
    neither arm pays it.
    """
    values = env_values()
    api_key = settings(values)[0]
    if provider_name(values) == 'gemini':
        tls_context()
        return
    with client(api_key) as warm:
        _ = warm.responses  # loads the Responses resource; no request is sent


def complete(system, user):
    """Send one request. Return (answer_text, input_tokens, output_tokens).

    Token counts are None when the provider omits usage, never a guessed 0.
    An 'incomplete' answer is returned with a warning. Any other status except
    'completed', or empty text, raises ProviderError. Every exception, including
    a timeout, is recorded in CALLS and the trace line before it propagates.
    """
    values = env_values()
    api_key, model = settings(values)
    if provider_name(values) == 'gemini':
        return complete_gemini(system, user, api_key, model)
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


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect becomes an HTTPError, so the key header is never resent to another address."""
    def redirect_request(self, *args, **kwargs):
        return None


def gemini_request(system, user):
    """The exact generateContent body. Thinking is left at the model default; temperature is not sent."""
    return {'systemInstruction': {'parts': [{'text': system}]},
            'contents': [{'role': 'user', 'parts': [{'text': user}]}],
            'generationConfig': {'maxOutputTokens': MAX_OUTPUT_TOKENS}}


def gemini_post(model, api_key, body):
    """One HTTPS POST: the key in a header (never the URL), finite timeout, no retries, no redirects followed."""
    request = urllib.request.Request(
        GEMINI_URL.format(model=urllib.request.quote(model, safe='-._')), method='POST',
        data=json.dumps(body).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key})
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=tls_context()), NoRedirect)
    with opener.open(request, timeout=TIMEOUT_S) as reply:
        return json.loads(reply.read().decode('utf-8'))


def gemini_usage(data):
    """Map usageMetadata to the recorder's token fields; thinking tokens count as output, as they are billed.

    The API's JSON omits a zero count, so an absent count is 0 only when promptTokenCount is present.
    Without usageMetadata or promptTokenCount every count is None, never a guessed 0.
    """
    usage = data.get('usageMetadata')
    if not isinstance(usage, dict) or not isinstance(usage.get('promptTokenCount'), int):
        return dict(input_tokens=None, cached_input_tokens=None, output_tokens=None, reasoning_tokens=None)
    thoughts = usage.get('thoughtsTokenCount', 0)
    return dict(input_tokens=usage['promptTokenCount'], cached_input_tokens=usage.get('cachedContentTokenCount', 0),
                output_tokens=usage.get('candidatesTokenCount', 0) + thoughts, reasoning_tokens=thoughts)


def complete_gemini(system, user, api_key, model):
    """complete() for PROVIDER=gemini: the same record, trace line, statuses and return shape.

    finishReason STOP is 'completed' and MAX_TOKENS is 'incomplete' (kept and flagged). Any other
    reason, or no candidate, raises ProviderError. Thought parts are never part of the answer.
    """
    record = dict(requested_model=model, model_id=None, response_id=None, status=None,
                  incomplete_reason=None, input_tokens=None, cached_input_tokens=None,
                  cache_write_tokens=None, output_tokens=None, reasoning_tokens=None, error=None)
    CALLS.append(record)
    try:
        data = gemini_post(model, api_key, gemini_request(system, user))
        candidate = (data.get('candidates') or [{}])[0]
        finish = candidate.get('finishReason')
        blocked = (data.get('promptFeedback') or {}).get('blockReason')
        status = {'STOP': 'completed', 'MAX_TOKENS': 'incomplete'}.get(finish) or str(
            finish or ('blocked_' + blocked if blocked else 'no_candidate')).lower()
        record.update(gemini_usage(data), model_id=data.get('modelVersion'), response_id=data.get('responseId'),
                      status=status, incomplete_reason='max_output_tokens' if status == 'incomplete' else None)
        parts = (candidate.get('content') or {}).get('parts') or []
        text = ''.join(p.get('text', '') for p in parts if isinstance(p, dict) and not p.get('thought'))
        if status not in ('completed', 'incomplete') or not text:
            raise ProviderError(f'no usable answer: status {status}, {len(text)} characters')
    except Exception as exc:
        code = getattr(exc, 'code', None)  # an HTTP status such as 429 (quota); never the body, which may echo input
        record['error'] = type(exc).__name__ + (f' {code}' if isinstance(code, int) else '')
        raise
    finally:
        print('provider-call ' + json.dumps(record), file=sys.stderr)
    if status == 'incomplete':
        print('warning: response incomplete (max_output_tokens)', file=sys.stderr)
    if record['input_tokens'] is None:
        print('warning: response has no usage; token counts recorded as None', file=sys.stderr)
    return text, record['input_tokens'], record['output_tokens']
