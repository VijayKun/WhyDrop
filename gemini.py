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
    system='You are WhyDrop. Use only the supplied monthly and state data, in the language requested. Use column labels. Ratings are 1 to 5. Show evidence, distinguish assumptions from observations. No refunds or causes are known. Payments are BRL. Mention unavailable data honestly. Plain text, no markdown. Max 160 words.'
    body=json.dumps({'systemInstruction':{'parts':[{'text':system}]},'contents':[{'parts':[{'text':json.dumps(ctx,ensure_ascii=False)},{'text':q}]}]}).encode()
    for model in ['gemini-3.1-flash-lite','gemini-2.5-flash-lite']:
        req=Request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',data=body,headers={'Content-Type':'application/json','x-goog-api-key':api_key()})
        try:
            result=json.load(urlopen(req,timeout=35))
            answer=''.join(p.get('text','') for p in result['candidates'][0]['content']['parts'] if not p.get('thought'))
            if not answer:raise ValueError()
            return {'answer':answer,'model':model}
        except HTTPError as e:
            if model=='gemini-2.5-flash-lite' or e.code not in (404,429,503):raise

