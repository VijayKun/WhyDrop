import os,json
from urllib.request import Request,urlopen
from urllib.error import HTTPError

def api_key():
    if os.environ.get('GEMINI_API_KEY'):return os.environ['GEMINI_API_KEY']
    if os.name=='nt':
        import gemkey
        return gemkey.key()
    raise RuntimeError('Gemini key missing')

def ask(city,q,ctx):
    system=(
        'You are WhyDrop, an ecommerce analytics assistant. '
        'Answer strictly from the supplied JSON summary. '
        'Use the exact field names and numbers provided; never invent or confuse metrics. '
        'Ratings are 1 to 5 stars. Payments are in BRL. Refunds and root causes are not in the dataset. '
        'Distinguish observed associations from assumptions/recommendations, and mention unavailable data honestly. '
        'Plain text only, no markdown symbols, max 160 words.'
    )
    body=json.dumps({'systemInstruction':{'parts':[{'text':system}]},'contents':[{'parts':[{'text':json.dumps(ctx,ensure_ascii=False)},{'text':q}]}]}).encode()
    last_err=None
    for model in ['gemini-3.1-flash-lite','gemini-2.5-flash-lite']:
        req=Request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',data=body,headers={'Content-Type':'application/json','x-goog-api-key':api_key()})
        try:
            result=json.load(urlopen(req,timeout=35))
            candidates=result.get('candidates') or []
            parts=candidates[0].get('content',{}).get('parts',[]) if candidates else []
            answer=''.join(p.get('text','') for p in parts if not p.get('thought')).strip()
            if not answer:raise ValueError('Empty response from '+model)
            return {'answer':answer,'model':model}
        except HTTPError as e:
            last_err=RuntimeError(f'Gemini HTTP {e.code} on {model}')
            if model=='gemini-2.5-flash-lite' or e.code not in (404,429,503):raise last_err
    if last_err:raise last_err

