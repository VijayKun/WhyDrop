import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def api_key():
    if os.environ.get('GEMINI_API_KEY'):
        return os.environ['GEMINI_API_KEY']
    if os.name == 'nt':
        import gemkey
        if not gemkey.path.exists():
            raise RuntimeError('Gemini key missing')
        return gemkey.key()
    raise RuntimeError('Gemini key missing')


def ask(city, q, ctx):
    system = (
        'You are WhyDrop, an ecommerce analytics assistant. '
        'Answer strictly from the supplied JSON summary. '
        'Use the exact numbers provided; never invent or confuse metrics. '
        'Write in natural, polished business English — never output raw JSON field names with underscores '
        '(say "late orders", "average rating", "late rate", "on-time orders", "rating gap"). '
        'Ratings are 1 to 5 stars. Payments are in BRL. Refunds and root causes are not in the dataset. '
        'Distinguish observed associations from assumptions/recommendations, and mention unavailable data honestly. '
        'Plain text only, no markdown symbols, max 160 words.'
    )
    body = json.dumps(
        {
            'systemInstruction': {'parts': [{'text': system}]},
            'contents': [{'parts': [{'text': json.dumps(ctx, ensure_ascii=False)}, {'text': q}]}],
        }
    ).encode()
    key = api_key()
    models = ['gemini-3.1-flash-lite', 'gemini-3.5-flash-lite', 'gemini-flash-lite-latest', 'gemini-2.5-flash']
    last_err = None
    for idx, model in enumerate(models):
        req = Request(
            'https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent',
            data=body,
            headers={'Content-Type': 'application/json', 'x-goog-api-key': key},
        )
        try:
            with urlopen(req, timeout=30) as resp:
                result = json.load(resp)
            candidates = result.get('candidates') or []
            parts = candidates[0].get('content', {}).get('parts', []) if candidates else []
            answer = ''.join(p.get('text', '') for p in parts if not p.get('thought')).strip()
            if not answer:
                raise ValueError('Empty response from ' + model)
            return {'answer': answer, 'model': model}
        except HTTPError as e:
            e.close()
            last_err = RuntimeError(f'Gemini HTTP {e.code} on {model}')
            if idx == len(models) - 1 or e.code not in (400, 404, 429, 500, 503):
                raise last_err
        except (URLError, TimeoutError, ValueError, json.JSONDecodeError) as e:
            last_err = RuntimeError(f'Gemini error on {model}: {type(e).__name__}')
            if idx == len(models) - 1:
                raise last_err
    if last_err:
        raise last_err
