import json
import os
import re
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


# Domain keywords that indicate a question belongs to the WhyDrop orders warehouse
_DOMAIN_TERMS = {
    'order', 'orders', 'rating', 'ratings', 'star', 'stars', 'score', 'scores', 'review', 'reviews',
    'late', 'delay', 'delayed', 'delays', 'delivery', 'deliveries', 'delivered', 'on-time', 'ontime',
    'time', 'timely', 'state', 'states', 'region', 'regions', 'regional', 'area', 'hotspot', 'hotspots',
    'month', 'months', 'monthly', 'trend', 'trends', 'drop', 'dropped', 'fell', 'fall', 'rise', 'rose',
    'change', 'changed', 'compare', 'comparison', 'versus', 'vs', 'gap', 'difference', 'improve',
    'improvement', 'fix', 'action', 'actions', 'recommend', 'recommendation', 'simulate', 'simulation',
    'what-if', 'whatif', 'projected', 'projection', 'payment', 'payments', 'brl', 'revenue', 'sales',
    'value', 'low', 'worst', 'best', 'top', 'highest', 'lowest', 'most', 'least', 'first', 'priority',
    'investigate', 'summary', 'summarize', 'brief', 'report', 'insight', 'insights', 'why', 'cause',
    'whydrop', 'olist', 'dataset', 'data', 'metric', 'metrics', 'kpi', 'kpis', 'percent', 'percentage',
    'rate', 'count', 'total', 'average', 'avg', 'jan', 'january', 'feb', 'february', 'mar', 'march',
    'apr', 'april', 'may', 'jun', 'june', 'jul', 'july', 'aug', 'august', 'sep', 'september',
    'oct', 'october', 'nov', 'november', 'dec', 'december', 'brazil', 'volume', 'csv', 'imported',
    'snowflake', 'next', 'step', 'steps', 'plan', 'focus', 'explain', 'analyze', 'analysis', 'finding',
    'findings', 'performance', 'problem', 'issue', 'issues', 'impact', 'affect', 'affected', 'risk',
}

_MISSING_FIELD_TERMS = {
    'refund': 'refunds or return amounts',
    'refunded': 'refunds or return amounts',
    'return': 'returns or refunds',
    'returns': 'returns or refunds',
    'email': 'customer emails or personal contact details',
    'phone': 'customer phone numbers',
    'address': 'customer addresses',
    'customer name': 'customer names or PII',
    'product': 'product names or categories',
    'products': 'product names or categories',
    'category': 'product categories',
    'categories': 'product categories',
    'sku': 'product SKUs',
    'seller': 'seller identities or rankings',
    'sellers': 'seller identities or rankings',
    'carrier': 'carrier/courier names',
    'courier': 'carrier/courier names',
    'profit': 'profit, cost, or margin figures',
    'margin': 'profit or margin figures',
    'ad spend': 'marketing or ad spend',
    'weather': 'weather data',
}

_MONTH_ALIASES = {
    'jan': '01', 'january': '01', 'feb': '02', 'february': '02',
    'mar': '03', 'march': '03', 'apr': '04', 'april': '04',
    'may': '05', 'jun': '06', 'june': '06', 'jul': '07', 'july': '07',
    'aug': '08', 'august': '08', 'sep': '09', 'september': '09',
    'oct': '10', 'october': '10', 'nov': '11', 'november': '11',
    'dec': '12', 'december': '12',
}

_OUT_OF_SCOPE_MSG = (
    'I can only answer questions about the connected WhyDrop orders dataset '
    '(ratings, delivery delays, monthly trends, regional hotspots, payment totals, and recovery scenarios).\n\n'
    'Try asking:\n'
    '• Which state should we investigate first this month, and why?\n'
    '• Compare late and on-time ratings.\n'
    '• What changed most compared with the previous month?'
)


def _available_states(ctx):
    states = ctx.get('state_summaries_ranked_by_late_orders') or []
    return {s.get('state', '').upper(): s for s in states if isinstance(s, dict) and s.get('state')}


def check_scope(q, ctx):
    """Deterministic pre-LLM guardrail to block off-topic or missing-column questions."""
    ql = q.lower().strip()
    tokens = set(re.findall(r'[a-z0-9-]+', ql))
    state_map = _available_states(ctx)
    mentioned_states = [st for st in state_map if re.search(rf'\b{re.escape(st.lower())}\b', ql)]

    # Explicitly flag requests for columns that do not exist in the warehouse schema
    # (Skip when generating the executive brief, which legitimately asks for limitations.)
    if 'findings:' not in ql and 'executive investigation' not in ql:
        for term, desc in _MISSING_FIELD_TERMS.items():
            if re.search(rf'\b{re.escape(term)}\b', ql):
                # Allow compound questions like "why did ratings drop" or "compare late orders"
                has_core_metric = bool(tokens & {'rating', 'ratings', 'late', 'delay', 'delayed', 'orders', 'stars', 'state', 'compare', 'trend'})
                if not has_core_metric:
                    return (
                        'missing_field',
                        f'The connected WhyDrop dataset does not include {desc}. '
                        'Available metrics are monthly order volume, average star rating (1–5), '
                        'late vs. on-time counts and ratings, low ratings (1–2 stars), '
                        'total payments (BRL), and state-level breakdowns.',
                    )

    # Check if the question touches ANY dataset term, state code, or year/month
    has_year_month = bool(re.search(r'\b20\d{2}-\d{2}\b', ql))
    has_domain_word = bool(tokens & _DOMAIN_TERMS)
    has_state = bool(mentioned_states)
    if not (has_domain_word or has_state or has_year_month):
        return ('out_of_scope', _OUT_OF_SCOPE_MSG)

    return ('in_scope', None)


def retrieve_context(q, ctx):
    """Lightweight deterministic RAG retriever that surfaces only the facts relevant to the question."""
    ql = q.lower()
    state_map = _available_states(ctx)
    all_states = ctx.get('state_summaries_ranked_by_late_orders') or []
    all_months = ctx.get('all_months') or []

    # 1. Match specific states mentioned in the question
    matched_states = [state_map[st] for st in state_map if re.search(rf'\b{re.escape(st.lower())}\b', ql)]

    # 2. Match specific months mentioned in the question
    wanted_mm = {mm for name, mm in _MONTH_ALIASES.items() if re.search(rf'\b{name}\b', ql)}
    wanted_ym = set(re.findall(r'\b20\d{2}-\d{2}\b', ql))
    matched_months = [
        m for m in all_months
        if isinstance(m, dict) and (m.get('month') in wanted_ym or (m.get('month', '')[-2:] in wanted_mm))
    ]

    # 3. Precompute top rankings & 50% what-if recovery estimate so the model never guesses math
    top_by_late = all_states[:5]
    top_by_rate = sorted(all_states, key=lambda s: (-s.get('late_rate_pct', 0), -s.get('late_orders', 0)))[:5]
    sel = ctx.get('selected_month') or {}
    what_if_50 = None
    if sel.get('reviewed_orders') and sel.get('late_orders') is not None and sel.get('on_time_avg_stars') is not None and sel.get('late_avg_stars') is not None:
        moved = round(sel['late_orders'] * 0.5)
        proj = sel['avg_stars'] + moved * (sel['on_time_avg_stars'] - sel['late_avg_stars']) / sel['reviewed_orders']
        what_if_50 = {
            'late_orders_moved_50pct': moved,
            'projected_avg_stars_50pct': round(proj, 2),
            'estimated_lift_stars_50pct': round(proj - sel['avg_stars'], 2),
        }

    retrieved = {
        'period': ctx.get('period'),
        'source': ctx.get('source'),
        'previous_month': ctx.get('previous_month'),
        'selected_month': sel,
        'what_if_50pct_estimate': what_if_50,
        'top_5_states_by_late_orders': top_by_late,
        'top_5_states_by_late_rate_pct': top_by_rate,
        'available_fields': [
            'month', 'reviewed orders', 'average rating (1-5)', 'late orders',
            'late rate %', 'on-time orders', 'late average rating', 'on-time average rating',
            'rating gap', 'low ratings (1-2 stars)', 'payments (BRL)', 'state summaries',
        ],
        'unavailable_fields': [
            'refunds', 'returns', 'root causes', 'seller names', 'product names/categories',
            'review text', 'carrier names', 'customer PII', 'profit/margin',
        ],
    }
    if matched_states:
        retrieved['matched_states_from_question'] = matched_states
    if matched_months:
        retrieved['matched_months_from_question'] = matched_months
    if any(w in ql for w in ('trend', 'all month', 'history', 'overall', 'compare month', 'across', 'drop', 'changed')):
        retrieved['all_months'] = all_months

    return retrieved


def ask(city, q, ctx):
    # Step 1: Deterministic scope check (blocks random off-topic questions instantly)
    status, guard_msg = check_scope(q, ctx)
    if status != 'in_scope':
        return {'answer': guard_msg, 'model': 'WhyDrop Guardrail', 'rag_status': status}

    # Step 2: Retrieve only the question-relevant facts & precomputed stats
    retrieved = retrieve_context(q, ctx)

    # Step 3: Strict grounded generation at temperature 0.0
    system = (
        'You are WhyDrop, a strictly grounded e-commerce analytics assistant. '
        'Answer ONLY using facts present in the retrieved JSON context below. '
        'If the question cannot be answered from the retrieved JSON context (or asks for general knowledge, trivia, coding, weather, sports, or anything outside this orders dataset), '
        'reply ONLY with: "I can only answer questions about the connected WhyDrop orders dataset. That information is not available in the warehouse." '
        'Never invent numbers, causes, refunds, products, sellers, or customer details. '
        'Copy all numbers exactly as given. '
        'Write in natural, polished business English — never output raw JSON field names with underscores '
        '(say "late orders", "average rating", "late rate", "on-time orders", "rating gap"). '
        'Distinguish observed associations from recommendations, and mention unavailable data honestly when relevant. '
        'Plain text only, no markdown symbols, max 160 words.'
    )
    body = json.dumps(
        {
            'systemInstruction': {'parts': [{'text': system}]},
            'generationConfig': {'temperature': 0.0, 'topP': 0.1, 'maxOutputTokens': 320},
            'contents': [
                {
                    'parts': [
                        {'text': 'RETRIEVED WAREHOUSE CONTEXT:\n' + json.dumps(retrieved, ensure_ascii=False)},
                        {'text': 'USER QUESTION:\n' + q},
                    ]
                }
            ],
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
            return {'answer': answer, 'model': model, 'rag_status': 'grounded'}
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
