import os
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
if hosted and 'live_db' not in ss:
    try:
        if not w.allowed('login',35):raise RuntimeError()
        ss.live_db=w.service()
    except Exception:
        st.error('Snowflake is busy. Retry in a minute.')
        if st.button('Retry connection'):st.rerun()
        st.stop()
preview=False
engine='Snowflake' if hosted or not w.local else 'SQLite · offline'
def download(label,content,filename):
    if not hosted:return st.download_button(label,content,filename)
    payload=base64.b64encode(content if isinstance(content,bytes) else content.encode()).decode()
    st.markdown(f'<a download="{filename}" href="data:application/octet-stream;base64,{payload}">{label}</a>',unsafe_allow_html=True)
with st.sidebar:
    ui.logo()
    page=ui.nav()
    demo=ss.table==w.default
    origin='Olist · Brazil' if demo else 'Imported orders'
    ui.markup(f'<div class="sourcebox"><i></i>{origin}<small>{engine}</small></div>')
    if st.button('Import CSV',icon=':material/upload_file:',width='stretch'):
        ss.page='Import CSV'
        st.rerun()
    if not demo and st.button('Restore Olist',width='stretch'):
        ss.table=w.default
        ss.page='Overview'
        st.rerun()
if page=='Import CSV':
    st.title('Import orders')
    st.write('Preview your CSV, then load it into a temporary table. The original Olist data stays unchanged.')
    download('Download sample CSV',(w.ROOT/'example_olist.csv').read_bytes(),'sample.csv')
    with st.container(border=True):
        st.markdown('**Choose an orders file**')
        st.caption('UTF-8 CSV · Up to 3 MB · Use non-sensitive orders only. Selecting a file sends it to this app for validation.')
        picker=st.components.v2.component('csvpicker',html='<label><input type="file" accept=".csv,text/csv" aria-label="Choose CSV file"></label><div role="status"></div>',
            css="""label{display:block;background:#eef9f7;border:2px dashed #66aaa4;border-radius:14px;padding:30px 15px;text-align:center}input{max-width:100%;color:#164445;font-size:15px}input::file-selector-button{background:#086e67;color:white;padding:12px 18px;border:0;border-radius:8px;cursor:pointer;margin-right:14px}div{color:#9b2525}""",
            js="""export default function({parentElement,setStateValue}){
            const el=parentElement.querySelector('input');
            el.onchange=async()=>{const f=el.files[0];const msg=parentElement.querySelector('div');
            if(!f||f.size>3000000||!f.name.toLowerCase().endsWith('.csv')){setStateValue('csv','');msg.textContent='Select a CSV up to 3 MB.';return;}
            msg.textContent='';setStateValue('csv',await f.text());};}""")
        chosen=picker(key='csvpicker',on_csv_change=lambda:None)
        raw=(getattr(chosen,'csv',None) or '').encode()
        st.caption('Required columns in order')
        st.markdown('**order_id · purchase_date · state · payment_brl · late · rating**')
        st.write('Use a unique ID, YYYY-MM-DD, two uppercase state letters, payment in BRL, 0 or 1 for late, and 1–5 stars. Include at least two months.')
    if raw:
        try:
            if len(raw)>3000000:raise ValueError('Use a file up to 3 MB.')
            rows=w.validate(raw)
        except Exception as exc:
            st.error(str(exc) if isinstance(exc,ValueError) else 'Invalid CSV. Check the sample file.')
            st.stop()
        st.subheader(f'{len(rows):,} orders ready')
        st.dataframe(pd.DataFrame(rows[:5],columns=w.columns.split(',')),hide_index=True,width='stretch')
        if st.button('Load orders',type='primary'):
            try:
                if hosted and not w.allowed('imports',12):raise ValueError('Import limit reached. Retry in one minute.')
                with st.spinner('Loading orders…'):ss.table=w.upload(raw,connection=ss.get('live_db'))
            except Exception as e:st.error(str(e) if isinstance(e,ValueError) else 'Could not load the file. Check the connection.')
            else:
                ss.page='Overview'
                st.rerun()
    st.stop()
t=ss.table
traces=[]
def rawquery(sql,params,mode,_connection,scope):
    with w.lock:
        cur=_connection.cursor()
        cur.execute(sql,params)
        return cur.fetchall(),getattr(cur,'sfqid',None)
query=st.cache_data(ttl=900,show_spinner=False)(rawquery)
def run(label,sql,params=()):
    try:
        if not demo:
            rows,qid=rawquery(sql,params,engine,ss.live_db if hosted else w.db,None)
        else:rows,qid=query(sql,params,engine,ss.live_db if hosted else w.db,None)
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
    st.markdown('**Team FrostByte**')
    st.markdown('[Dataset ↗](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [GitHub ↗](https://github.com/VijayKun/WhyDrop)')
options=[r[0] for r in months[1:]]
ui.markup(f'<div class="crumb">WhyDrop　 /　 {origin}<span class="status"><i></i>{engine}</span></div>')
heading,periodfilter=st.columns([3,1],vertical_alignment='center')
with periodfilter:
    selected=st.selectbox('Investigation month',options,index=options.index('2018-03') if demo else len(options)-1,format_func=label,key='month'+t)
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
with heading:
    title={'Overview':'Ratings overview','What-if lab':'Delivery simulator','AI report & chat':'AI analyst','Order evidence':'Order evidence','SQL explorer':'SQL explorer'}[page]
    ui.markup(f'<h1>{title}</h1><div class="subtitle">{label(selected)} compared with {label(a[0])} · {int(b[1]):,} reviewed orders</div>')
def stars(v):return f'{v:.2f}' if v is not None else 'N/A'
if page=='Overview':
    ui.metrics(months,i,rate)
    left,right=st.columns([1.85,1])
    with left,st.container(key='trend'):
        ui.markup('<div class="charttitle">Customer rating trend</div><div class="muted">Average stars per month · '+label(months[0][0])+' – '+label(months[-1][0])+'</div>')
        import altair as alt
        df=pd.DataFrame({'Month':[label(r[0]) for r in months],'Stars':[r[2] for r in months],'Late %':[rate(r) for r in months]})
        low=max(1,float(df.Stars.min())-.08)
        high=min(5,float(df.Stars.max())+.08)
        labels=list(df.Month)
        graph=alt.Chart(df).encode(
            x=alt.X('Month:O',title=None,sort=labels,axis=alt.Axis(labelAngle=0,labelExpr="substring(datum.label,0,3)" if len({x[-4:] for x in labels})==1 else "datum.label",labelOverlap=True)),
            y=alt.Y('Stars:Q',scale=alt.Scale(domain=[low,high]),title=None,axis=alt.Axis(tickCount=5)),
            tooltip=['Month',alt.Tooltip('Stars',format='.2f'),alt.Tooltip('Late %',format='.1f')])
        focus=graph.transform_filter(alt.datum.Month==label(selected))
        plot=(graph.mark_area(color='#dff6f1').encode(y2=alt.Y2(datum=low))+
              graph.mark_line(point=alt.OverlayMarkDef(size=48,filled=True,fill='white',stroke='#079489'),color='#079489',strokeWidth=3)+
              focus.mark_circle(size=130,color='#075e59',opacity=1)+
              focus.mark_text(dy=-17,fontWeight='bold',fontSize=13,color='#075e59').encode(text=alt.Text('Stars:Q',format='.2f')))
        st.altair_chart(plot.properties(height=243,background='#ffffff').configure_view(stroke=None).configure_axis(domain=False,ticks=False,gridColor='#e8edf6',labelColor='#50637e',labelPadding=9),width='stretch',theme=None)
    with right:
        ui.comparison(b,label(selected))
    table,story=st.columns([1.85,1])
    with table:ui.regions(states)
    with story:
        ui.insight(b,headline)
        st.button('Explore scenario',icon=':material/tune:',on_click=lambda:ss.update(page='What-if lab'),width='stretch')
    st.caption(f'{int(sum(r[1] for r in months)):,} orders in this dataset · pp = percentage points · '+('One latest review per delivered order with payment data. Late means after the estimated calendar date.' if demo else 'Each uploaded row represents one rated order.'))
elif page=='What-if lab':
    ui.metrics(months,i,rate)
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
elif page=='AI report & chat':
    if preview:
        ui.insight(b,headline)
        ui.markup(f'<div class="brief"><h3>Delivery review · {label(selected)}</h3><p>Of {int(b[1]):,} reviewed orders, {int(b[3]):,} arrived late. On-time orders averaged {stars(b[5])} stars and late orders averaged {stars(b[4])}.</p><p><b>Next step</b>　Compare similar routes and sellers before testing a delivery change in the What-if lab.</p></div>')
        ui.markup('<div class="previewnote"><strong>Read-only preview</strong><p>Open the local Snowflake app for Gemini reports, chat and CSV imports.</p><a href="https://github.com/VijayKun/WhyDrop#run-with-snowflake" target="_blank" rel="noopener">Local setup guide ↗</a></div>')
    else:
        ui.insight(b,headline)
        st.subheader('Investigate with Gemini')
        st.caption('Only the question, monthly statistics and state summaries go to Google Gemini. No order IDs. AI responses can contain errors.')
        consent=demo or st.checkbox('Send this imported dataset’s aggregate summaries to Google for this request.',key='consent'+t)
        key=t+selected
        question=st.text_input('Ask about these orders',placeholder=f"How did late orders compare with on-time orders in {label(selected)}?",max_chars=500)
        x,y=st.columns(2)
        gen=x.button('Generate AI report',type='primary',disabled=not consent)
        chat=y.button('Ask WhyDrop',disabled=not (question.strip() and consent))
        if hosted and (gen or chat) and not w.allowed('ai',15):
            st.warning('AI usage limit reached. Try again in one minute.')
            st.stop()
        if gen or chat:
            prompt='Write a short executive investigation with Findings, Possible explanation, Limitations, and One measurable next step. Compare the two selected months and quantify the late and on-time rating gap. Use under 140 words.' if gen else question
            facts=dict(periodLabels=period,source=engine,columns=['month','reviewed orders','average stars','late count','late stars','on-time stars','1-2 star count','payments BRL','change in stars'],months=months,selected=selected,stateColumns=['state','orders','stars','late count','low reviews'],currentStates=states)
            with st.spinner('Examining the query results…'):
                try:
                    from gemini import ask
                    result=ask('Brazil',prompt,facts)
                    ss[key+('report' if gen else 'chat')]=result['answer']+'\n\n'+result['model']+' · '+engine
                except Exception as e:st.warning('Gemini unavailable. Check the key or quota. The SQL findings remain available.')
        if key+'chat' in ss:ui.markup('<div class="brief response">'+html.escape(ss[key+'chat'])+'</div>')
        if key+'report' in ss:
            ui.markup('<div class="brief response">'+html.escape(ss[key+'report'])+'</div>')
            download('Download report',period+'\n'+ss[key+'report'],'WhyDrop-report.txt')
elif page=='Order evidence':
    st.markdown('#### Orders by state')
    st.dataframe(pd.DataFrame(states,columns=['State','Orders','Stars','Late','Low ratings']),hide_index=True,width='stretch')
    st.markdown('#### Lowest ratings · up to 100 orders')
    st.dataframe(pd.DataFrame(evidence,columns=['Order ID','Purchased','State','BRL','Late flag','Stars']),hide_index=True,width='stretch')
elif page=='SQL explorer':
    st.markdown('#### Query evidence')
    st.write(('SQLite · ' if engine.startswith("SQLite") else 'WHYDROP_OLIST.PUBLIC.')+t)
    st.caption('SQL results are cached for 15 minutes. A query ID links a result to Snowflake Query History.')
    for name,statement,params,qid in traces:
        st.markdown('**'+name+'**')
        with st.expander('View SQL · '+name):
            st.code(statement,language='sql')
        st.caption(('Bound month '+params[0]+' · ' if params else '')+(qid or 'Local run'))

