"""Presentation helpers for the Streamlit experience."""
import base64
import math
import streamlit as st

def markup(s):
    st.markdown(s,unsafe_allow_html=True)

def image(svg,css=''):
    url=base64.b64encode(svg.encode()).decode()
    return f'<img alt="" class="{css}" src="data:image/svg+xml;base64,{url}">'

def styles():
    markup("""<style>
    :root {--ink:#10203b;--muted:#52637b;--line:#dce4ef;--accent:#195add}
    .stApp{font-variant-numeric:tabular-nums}
    h1,h2,h3,h4{ text-wrap:balance }p{ text-wrap:pretty }
    header[data-testid=stHeader]{background:transparent;height:2.2rem}
    .stMainBlockContainer{max-width:1500px;padding:2.6rem 3.2% 3rem}
    [data-testid=stSidebar]{background:white;border-right:1px solid var(--line)}
    [data-testid=stSidebarUserContent]{padding:1.5rem 1.25rem}
    [data-testid=stSidebar] hr{margin:4px 0}
    [data-testid=stSidebar] [data-testid=stCaptionContainer] p{color:var(--muted)}
    [data-testid=stSidebar] [data-testid=stForm]{background:#f5f8ff;border:1px solid #dbe6ff;border-radius:14px}
    [data-testid=stSidebar] [data-testid=stForm] button{width:100%}
    .brand,.wdrow,.metrichead,.stamp{display:flex;align-items:center;gap:10px}
    .brand{font-size:24px;font-weight:750;margin-bottom:10px;color:var(--ink)}
    .brand img{width:35px;height:35px}
    .wdrow{justify-content:space-between;flex-wrap:wrap}
    .wdrow h1{font-size:26px;line-height:1.2;padding:0;color:var(--ink)}
    .stamp,.pill{font-size:13px;font-weight:600;color:#234d9d;background:#e9f0ff;border-radius:8px;padding:7px 11px}
    .stamp:before{content:"";width:7px;height:7px;border-radius:50%;background:#2a64da}
    .wdsub{font-size:13px;color:var(--muted);margin-top:5px;line-height:1.5}
    .banner{margin:18px 0 16px}.kpis{margin-bottom:12px}.banner,.panel{background:#0c2246;color:white;position:relative;isolation:isolate;overflow:hidden;padding:23px 28px;border-radius:18px}
    .waves{position:absolute;right:0;top:0;width:43%;height:100%;object-fit:fill;z-index:-1}
    .banner h2{font-size:clamp(24px,2.35vw,38px);padding:6px 0;line-height:1.24;color:white}
    .banner .detail{color:#dae7ff;font-size:14px;max-width:57%}
    .eyebrow{color:#a9c9ff;font-size:13px;font-weight:600}
    .kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
    .kpi,.compare{background:white;border-radius:15px;border:1px solid var(--line);padding:17px 19px;position:relative}
    .metrichead{font-weight:550;font-size:14px;color:#495c77;gap:8px}
    .metrichead img{height:18px;width:18px}
    .value{color:var(--ink);font-size:28px;line-height:1.35;font-weight:700;margin:7px 0}
    .change{color:#176244;background:#e6f7ef;font-size:12px;padding:3px 7px;border-radius:6px;font-weight:600}
    .bad{background:#fff0ef;color:#ae3234}
    .same{background:#edf2f8;color:#405571}
    .spark{width:36%;max-width:98px;right:14px;bottom:17px;position:absolute}
    .compare{padding:21px;min-height:308px}
    .compare h3,.charttitle{font-size:18px;font-weight:650;color:var(--ink);padding:0}
    .track{background:#eaf0f8;border-radius:8px;height:9px;overflow:hidden;margin:8px 0 4px}
    .track i{display:block;background:var(--accent);height:100%;border-radius:8px}
    .compare .wdrow{font-size:14px;margin-top:18px}
    .compare .wdrow b{font-size:17px}
    .compare .gap{border-top:1px solid var(--line);padding-top:14px;margin-top:16px;color:#224da1;font-weight:600;font-size:14px}
    .panel b{display:block;font-size:36px;margin:5px 0}
    [data-testid=stTabs] button p{font-weight:600;font-size:14px}
    [data-testid=stTabs] [role=tablist]{gap:24px}
    [data-testid=stTabs] [role=tabpanel]{padding-top:14px}
    [data-testid=stMain] [data-testid=stVerticalBlockBorderWrapper]{background:white;border-color:var(--line)}
    [data-testid=stMain] [data-testid=stText]{white-space:pre-wrap;background:white;padding:20px;border:1px solid var(--line);border-radius:14px;line-height:1.65}
    .stApp :focus-visible{outline:3px solid #2464f2;outline-offset:3px}
    [data-testid=stTabs] [role=tab]{flex:0 0 auto;white-space:nowrap}
    [data-testid=stTabs] [role=tablist]{overflow-x:auto;scrollbar-width:thin}
    [data-testid=stTabs] [role=tab] p{white-space:nowrap;word-break:normal}
    [data-testid=stMain] [data-testid=stVerticalBlock]:has(> [data-testid=stElementContainer] [data-testid=stVegaLiteChart]){background:white}
    [data-testid=stSidebar] [data-testid=stCaptionContainer] p{opacity:1;color:#4d6079}
    @media(max-width:1130px){.spark{width:27%;right:8px}.kpi{padding:14px 12px}.metrichead{font-size:13px}.kpis{gap:9px}}
    @media(max-width:980px){.kpis{grid-template-columns:1fr 1fr}.waves{width:40%}.banner .detail{max-width:73%}}
    @media(max-width:620px){.banner{margin:18px 0 16px}.kpis{margin-bottom:12px}.banner,.panel{padding:18px}.banner .detail{max-width:100%}.waves{opacity:.12;width:50%}.wdrow h1{font-size:23px}.value{font-size:23px}.spark{width:30%;bottom:12px}.metrichead{font-size:12px;gap:4px}.metrichead img{width:15px}.stMainBlockContainer{padding:3rem 14px 2rem}.change{font-size:11px}}
    </style>""")

def logo():
    mark=image('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#185ae7"/><path fill="#fff" d="M20 5C15 13 7 19 8 26l9-9 5 5 6-6Z"/><path fill="#9fd5ff" d="M10 30l7-7 5 5 9-9C38 33 19 40 10 30"/></svg>')
    markup(f'<div class="brand">{mark} WhyDrop</div>')

@st.cache_data(show_spinner=False)
def landscape():
    # Contour lines echo the falling and rebounding rating series.
    lines=[]
    for i in range(37):
        t=i/36
        y=117
        d=f'M0 {y} C90 {y} 147 {12+200*t} 257 {77+104*t} S400 {-97+378*t} 580 {40+168*t}'
        lines.append(f'<path d="{d}" stroke="{["#4176ed","#75bbff","#285fdb"][i//13]}" opacity="{.2+min(i,12)*.05:.2f}"/>')
    return image('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 180" preserveAspectRatio="none" fill="none"><g stroke-width="1.1">'+''.join(lines)+'</g></svg>','waves')

def hero(period,engine,demo,headline,a,b,rate):
    label='Olist · Brazil' if demo else 'Imported orders'
    markup(f'<div class="wdrow"><div><h1>Customer ratings</h1><div class="wdsub">{label} &nbsp; / &nbsp; {period}</div></div><span class="stamp">{engine}</span></div>')
    markup(f'<section class="banner">{landscape()}<div class="eyebrow">Monthly investigation</div><h2>{headline}</h2><div class="detail">The average moved from <b>{a[2]:.2f}</b> to <b>{b[2]:.2f}</b> out of 5. The late delivery rate went from <b>{rate(a):.1f}%</b> to <b>{rate(b):.1f}%</b>.</div></section>')

def metrics(months,i,rate):
    defs=[
        ('Reviewed orders',lambda r:r[1],',.0f','','','M3 7 12 3 21 7V17L12 21 3 17Z M3 7 12 11 21 7M12 11V21'),
        ('Average rating',lambda r:r[2],'.2f',' / 5','','M12 2 15 9 22 9 17 14 19 21 12 17 5 21 7 14 2 9 9 9Z'),
        ('Late deliveries',rate,'.1f','%',' pp','M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 6V12L16 14'),
        ('1–2 star reviews',lambda r:r[6],',.0f','','','M3 4H21V17H9L3 21Z M12 7V11M12 14V14.2')]
    parts=[]
    for j,(title,fn,fmt,suffix,unit,path) in enumerate(defs):
        values=list(map(fn,months))
        v=values[i];change=v-values[i-1]
        cls='same' if round(change,2)==0 else 'bad' if (change<0)==(j<2) else ''
        icon=image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#195add" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"><path d="{path}"/></svg>')
        xy=[(4+92*k/(len(values)-1),30-24*(n-min(values))/(max(values)-min(values) or 1)) for k,n in enumerate(values)]
        pts=' '.join(f'{x:.1f},{y:.1f}' for x,y in xy)
        spark=image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 36"><polyline points="{pts}" fill="none" stroke="#6896ed" stroke-width="2" stroke-linejoin="round"/><circle cx="{xy[i][0]}" cy="{xy[i][1]}" r="3.7" fill="#1455ce"/></svg>','spark')
        parts.append(f'<div class="kpi"><div class="metrichead">{icon}{title}</div><div class="value">{v:{fmt}}{suffix}</div><span class="change {cls}">{change:+{fmt}}{unit}</span>{spark}</div>')
    markup('<div class="kpis">'+''.join(parts)+'</div>')

def comparison(b,label):
    s='<section class="compare"><h3>Delivery comparison</h3><div class="wdsub">Average stars out of 5 · '+label+'</div>'
    for name,x,n,ink in [('On time',b[5],b[1]-b[3],'#1c5de5'),('Late',b[4],b[3],'#7399df')]:
        v='N/A' if x is None else f'{x:.2f}'
        s+=f'<div class="wdrow">{name}<b>{v}</b></div><div class="track"><i style="width:{(x or 0)*20}%;background:{ink}"></i></div><div class="wdsub">{int(n):,} orders</div>'
    text='Both groups need orders for comparison.'
    if None not in (b[4],b[5]):
        diff=b[5]-b[4]
        text=f'Late orders rated {abs(diff):.2f} stars '+('lower' if diff>0 else 'higher') if abs(diff)>.005 else 'The groups have similar ratings.'
    markup(s+'<div class="gap">'+text+'</div></section>')

