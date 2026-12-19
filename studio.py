import os,hmac,time
import streamlit as st
import pandas as pd
import warehouse as w
import json,base64,html
from pathlib import Path
from datetime import datetime
st.set_page_config(page_title='WhyDrop | Olist',page_icon='📉',layout='wide',initial_sidebar_state='auto')
import design as ui
ui.styles()
ss=st.session_state
if 'table' not in ss:ss.table=w.default
hosted=getattr(w,'preview',False)
expected=os.getenv('WHYDROP_JUDGE_CODE','')
def download(label,content,filename):
    if not hosted:return st.download_button(label,content,filename)
    payload=base64.b64encode(content if isinstance(content,bytes) else content.encode()).decode()
    st.markdown(f'<a download="{filename}" href="data:application/octet-stream;base64,{payload}">{label}</a>',unsafe_allow_html=True)
with st.sidebar:
    ui.logo()
    if hosted and expected and os.getenv('WHYDROP_SNOWFLAKE'):
        if 'live_db' not in ss:
            with st.form('unlock',clear_on_submit=True):
                entered=st.text_input('Judge code',type='password',max_chars=64)
                if st.form_submit_button('Open live demo',type='primary'):
                    if hmac.compare_digest(entered.strip().encode(),expected.encode()):
                        try:
                            with st.spinner('Connecting to Snowflake…'):
                                ss.live_db=w.service()
                                st.rerun()
                        except Exception:
                            st.error('Snowflake connection failed. Check service access.')
                    else:st.error('Incorrect judge code.')
        elif st.button('Lock live demo'):
            ss.live_db.close()
            ss.clear()
            st.rerun()
    connected=hosted and 'live_db' in ss
    preview=hosted and not connected
    engine='Snowflake' if connected or not w.local else 'SQLite · public preview' if preview else 'SQLite · offline'
    st.caption('Data source')
    st.markdown('**'+engine+'**')
    demo=ss.table==w.default
    st.caption('Olist  /  Brazil  ·  2018' if demo else 'Uploaded orders')
    if preview:
        st.caption('Unlock live queries and AI with your judge code.')
        st.link_button('Run with Snowflake', 'https://github.com/VijayKun/WhyDrop#run-with-snowflake')
    else:
        with st.expander('Import CSV'):
            st.caption('Unique order ID, YYYY-MM-DD, two-letter state, BRL amount, late flag 0 or 1, rating 1–5. Include two months or more.')
            download('Sample CSV',(w.ROOT/'example_olist.csv').read_bytes(),'sample.csv')
            if hosted:
                chooser=st.components.v2.component("judge_orders",
                    html='<input type="file" accept=".csv,text/csv" aria-label="Orders CSV" style="width:100%"><div role="status"></div>',
                    js="""export default function({parentElement,setStateValue}) {
                        const input=parentElement.querySelector('input');
                        input.onchange=async()=>{
                            const f=input.files[0];
                            const status=parentElement.querySelector('div');
                            if (!f || f.size>3000000) {
                                status.textContent='Choose a CSV up to 3 MB.';
                                setStateValue('csv','');return;
                            }
                            setStateValue('csv',await f.text());
                        };
                    }""")
                st.caption("Orders CSV · 3 MB max")
                result=chooser(key="orders_input",on_csv_change=lambda:None)
                raw=(getattr(result,"csv",None) or "").encode()
                if raw:st.caption(f"{len(raw):,} bytes ready")
            else:
                file=st.file_uploader('Orders · 12 MB max',type='csv')
                raw=file.getvalue() if file else None
            st.caption('Local processing only.' if engine.startswith("SQLite") else 'Uploads to a temporary Snowflake table for this server session. Use non-sensitive data.')
            if st.button('Load orders',disabled=not raw):
                try:
                    if hosted and len(raw)>3000000:raise ValueError('Use up to 3 MB.')
                    ss.table=w.upload(raw,connection=ss.get('live_db'))
                except Exception as e:st.error(str(e) if isinstance(e,ValueError) else 'Import failed. Check file format and connection.')
                else:st.rerun()
        if not demo and st.button('Restore Olist'):ss.table=w.default;st.rerun()
t=ss.table
traces=[]
@st.cache_data(ttl=900,show_spinner=False)
def query(sql,params,mode,_connection,scope):
    with w.lock:
        cur=_connection.cursor()
        cur.execute(sql,params)
        return cur.fetchall(),getattr(cur,'sfqid',None)
def run(label,sql,params=()):
    try:
        rows,qid=query(sql,params,engine,ss.live_db if connected else w.db,ss.setdefault('scope',os.urandom(16).hex()) if connected and not demo else None)
    except Exception:
        if not hosted:raise
        st.error('Query failed. Reload the page and reopen the live demo.')
        st.stop()
    traces.append((label,sql,params,qid))
    return rows
fields="""COUNT(*), AVG(1.0*rating), SUM(late),
AVG(CASE WHEN late=1 THEN 1.0*rating END),
AVG(CASE WHEN late=0 THEN 1.0*rating END),
SUM(CASE WHEN rating<=2 THEN 1 ELSE 0 END), SUM(payment_brl)"""
month='SUBSTR(purchase_date,1,7)'
months=run('Monthly trend',f"""WITH stats AS (
 SELECT {month} AS ym, {fields.split(',')[0]} AS n,
 AVG(1.0*rating) AS stars, SUM(late) AS delays,
 AVG(CASE WHEN late=1 THEN rating*1.0 END) AS late_avg,
 AVG(CASE WHEN late=0 THEN rating*1.0 END) AS prompt_avg,
 SUM(CASE WHEN rating<=2 THEN 1 ELSE 0 END) AS low_count,
 SUM(payment_brl) AS paid FROM {t} GROUP BY 1)
 SELECT *,stars-LAG(stars) OVER (ORDER BY ym) AS change_stars FROM stats ORDER BY ym""")
def clean(rows):return [[float(x) if x is not None and not isinstance(x,str) else x for x in r] for r in rows]
months=clean(months)
def label(m):return datetime.strptime(m,'%Y-%m').strftime('%b %Y')
with st.sidebar:
    st.divider()
    options=[r[0] for r in months[1:]]
    selected=st.selectbox('Investigation month',options,index=options.index('2018-03') if demo else len(options)-1,format_func=label,key='month'+t)
    st.caption('Changes use the previous available month.')
    st.divider()
    st.markdown('**Team FrostByte**')
    st.link_button('Kaggle · Olist ↗','https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce')
    st.caption('Streamlit  /  '+engine)
i=options.index(selected)+1
a,b=months[i-1:i+1]
period=label(a[0])+' → '+label(b[0])
rate=lambda r:100*r[3]/r[1]
gap=b[2]-a[2]
states=clean(run('State comparison',f"""SELECT state, COUNT(*), AVG(rating*1.0), SUM(late),
 SUM(CASE WHEN rating<=2 THEN 1 ELSE 0 END)
 FROM {t} WHERE {month}=? GROUP BY state ORDER BY 2 DESC,1""",(selected,)))
evidence=run('Evidence',f"""SELECT order_id,purchase_date,state,payment_brl,late,rating FROM {t}
 WHERE {month}=? ORDER BY rating, late DESC, order_id LIMIT 100""",(selected,))
direction='fell' if gap<0 else 'rose'
headline=f'Ratings {direction} {abs(gap):.2f} stars' if abs(gap)>.0049 else 'Ratings held steady'
ui.hero(period,engine,demo,headline,a,b,rate)
ui.metrics(months,i,rate)
overview,sim,ai,proof,sqltab=st.tabs(['Overview','What-if lab','AI report & chat','Order evidence','SQL explorer'])
def stars(v):return f'{v:.2f}' if v is not None else 'N/A'
with overview:
    left,right=st.columns([1.6,1])
    with left,st.container(border=True):
        ui.markup('<div class="charttitle">Rating trend</div><div class="wdsub">Monthly average · '+label(months[0][0])+' – '+label(months[-1][0])+'</div>')
        import altair as alt
        df=pd.DataFrame({'Month':[label(r[0]) for r in months],'Stars':[r[2] for r in months],'Late %':[rate(r) for r in months]})
        low=max(1,float(df.Stars.min())-.08)
        high=min(5,float(df.Stars.max())+.08)
        labels=list(df.Month)
        graph=alt.Chart(df).encode(
            x=alt.X('Month:O',title=None,sort=labels,axis=alt.Axis(labelAngle=0,labelExpr="substring(datum.label,0,3)" if len(labels)<=12 else "datum.label",labelOverlap=True)),
            y=alt.Y('Stars:Q',scale=alt.Scale(domain=[low,high]),title=None,axis=alt.Axis(tickCount=5)),
            tooltip=['Month',alt.Tooltip('Stars',format='.2f'),alt.Tooltip('Late %',format='.1f')])
        focus=graph.transform_filter(alt.datum.Month==label(selected))
        plot=(graph.mark_area(color='#eaf1ff').encode(y2=alt.Y2(datum=low))+
              graph.mark_line(point=alt.OverlayMarkDef(size=48,filled=True,fill='white',stroke='#205feb'),color='#205feb',strokeWidth=3)+
              focus.mark_circle(size=130,color='#154cce',opacity=1)+
              focus.mark_text(dy=-17,fontWeight='bold',fontSize=13,color='#154cce').encode(text=alt.Text('Stars:Q',format='.2f')))
        st.altair_chart(plot.properties(height=195).configure_view(stroke=None).configure_axis(domain=False,ticks=False,gridColor='#e8edf6',labelColor='#50637e',labelPadding=9),width='stretch',theme=None)
    with right:
        ui.comparison(b,label(selected))
    st.caption('Seller, product and route may differ across groups. These comparisons cannot establish cause.')
    st.caption(f'{int(sum(r[1] for r in months)):,} orders in this dataset · pp = percentage points · '+('One latest review per delivered order with payment data. Late means after the estimated calendar date.' if demo else 'Each uploaded row represents one rated order.'))
with sim:
    st.subheader('What if more orders arrived on time?')
    if None in (b[4],b[5]):
        st.warning('This month needs both late and on-time orders to estimate a difference. Choose a different month.')
    else:
        share=st.slider('Share of late orders moved to on time (%)',0,100,50,5)
        n=round(b[3]*share/100)
        projected=b[2]+n*(b[5]-b[4])/b[1]
        st.markdown(f'<div class="panel">Projected average rating　 /　{label(selected)}<br><b>{projected:.2f} ★</b>　{projected-b[2]:+.2f} stars · {n:,} orders moved</div>',unsafe_allow_html=True)
        st.write(f'Current average + ({n:,} ÷ {int(b[1]):,}) × ({b[5]:.2f} − {b[4]:.2f})')
        st.caption('Assumes moved orders receive the observed on-time average. Order volume and all other ratings stay fixed. This scenario is not a causal forecast.')
        download('Save scenario',f'{period}\n{n} late orders shifted. Projected rating {projected:.3f}. Assumes the observed on-time average.', 'scenario.txt')
with ai:
    if preview:
        st.info('This preview uses the public dataset. Enter the judge code in the sidebar for Snowflake, Gemini and CSV imports.')
        st.write(f'{headline}. Of {int(b[1]):,} reviewed orders, {int(b[3]):,} arrived late. Average ratings were {stars(b[4])} for late deliveries and {stars(b[5])} for on-time deliveries.')
    else:
        st.subheader('Investigate with Gemini')
        st.caption('Only the question, monthly statistics and state summaries go to Google Gemini. No order IDs. AI responses can contain errors.')
        consent=demo or st.checkbox('Send this imported dataset’s aggregate summaries to Google for this request.')
        key=t+selected
        question=st.text_input('Ask about these orders',placeholder=f"How did late orders compare with on-time orders in {label(selected)}?",max_chars=500)
        x,y=st.columns(2)
        gen=x.button('Generate AI report',type='primary',disabled=not consent)
        chat=y.button('Ask WhyDrop',disabled=not (question.strip() and consent))
        if hosted and (gen or chat):
            recent=[x for x in ss.get('requests',[]) if time.monotonic()-x<60]
            if len(recent)>=5:
                st.info('Five questions per minute. Please wait and try again.')
                gen=chat=False
            else:ss.requests=recent+[time.monotonic()]
        if gen or chat:
            prompt='Write a short executive investigation with Findings, Possible explanation, Limitations, and One measurable next step. Compare the two selected months and quantify the late and on-time rating gap. Use under 140 words.' if gen else question
            facts=dict(periodLabels=period,source=engine,columns=['month','reviewed orders','average stars','late count','late stars','on-time stars','1-2 star count','payments BRL','change in stars'],months=months,selected=selected,stateColumns=['state','orders','stars','late count','low reviews'],currentStates=states)
            with st.spinner('Examining the query results…'):
                try:
                    from gemini import ask
                    result=ask('Brazil',prompt,facts)
                    ss[key+('report' if gen else 'chat')]=result['answer']+'\n\n'+result['model']+' · '+engine
                except Exception as e:st.warning('Gemini unavailable. Check the key or quota. The SQL findings remain available.')
        if key+'chat' in ss:st.text(ss[key+'chat'])
        if key+'report' in ss:
            st.text(ss[key+'report'])
            download('Download report',period+'\n'+ss[key+'report'],'WhyDrop-report.txt')
with proof:
    st.markdown('#### Orders by state')
    st.dataframe(pd.DataFrame(states,columns=['State','Orders','Stars','Late','Low ratings']),hide_index=True,width='stretch')
    st.markdown('#### 100 lowest ratings · late orders first within ties')
    st.dataframe(pd.DataFrame(evidence,columns=['Order ID','Purchased','State','BRL','Late flag','Stars']),hide_index=True,width='stretch')
with sqltab:
    st.markdown('#### Query evidence')
    st.write(('Local SQLite · ' if engine.startswith("SQLite") else 'WHYDROP_OLIST.PUBLIC.')+t)
    st.caption('SQL results are cached for 15 minutes. A query ID links a result to Snowflake Query History.')
    for name,statement,params,qid in traces:
        st.markdown('**'+name+'**')
        st.code(statement,language='sql')
        st.caption(('Bound month '+params[0]+' · ' if params else '')+(qid or 'Local run'))

