"""WhyDrop dashboard components. Chart values always come from the SQL results."""
import streamlit as st
import base64
from pathlib import Path

def markup(text):
    st.markdown(text,unsafe_allow_html=True)

def image(svg,css=''):
    src=base64.b64encode(svg.encode()).decode()
    return f'<img alt="" class="{css}" src="data:image/svg+xml;base64,{src}">'

def styles():
    markup('<style>'+Path(__file__).with_name('dashboard.css').read_text(encoding='utf8')+'</style>')

def logo():
    mark=image('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><path fill="#54e0cf" d="M20 1C14 11 1 19 3 29L15 16l6 6 10-9Z"/><path fill="#e3fffc" d="m6 33 9-10 6 6 13-13C44 34 20 47 6 33Z"/></svg>')
    markup(f'<div class="brand">{mark}WhyDrop</div>')

def nav():
    pages=[('Overview','space_dashboard'),('What-if lab','tune'),('AI report & chat','auto_awesome'),('Order evidence','receipt_long'),('SQL explorer','code')]
    ss=st.session_state
    ss.setdefault('page','Overview')
    def go(name):ss.page=name
    markup('<div class="sectionlabel">Workspace</div>')
    with st.container(key='navigation',gap=None):
        for i,(name,icon) in enumerate(pages):
            st.button(name,icon=f':material/{icon}:',width='stretch',type='primary' if name==ss.page else 'secondary',key=f'nav{i}',on_click=go,args=(name,))
    return ss.page

def metrics(months,i,rate):
    defs=[('Average rating',lambda r:r[2],'.2f','<small> / 5</small>','','M12 2 15 9 22 9 17 14 19 21 12 17 5 21 7 14 2 9 9 9Z'),
        ('Reviewed orders',lambda r:r[1],',.0f','','','M3 7 12 3 21 7V17L12 21 3 17Z M3 7 12 11 21 7M12 11V21'),
        ('Late deliveries',rate,'.1f','%',' pp','M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 6V12L16 14'),
        ('Low ratings',lambda r:r[6],',.0f','','','M3 4H21V17H9L3 21Z M12 7V11M12 14V14.2')]
    parts=[]
    for j,(title,fn,fmt,suffix,unit,path) in enumerate(defs):
        v,prev=fn(months[i]),fn(months[i-1])
        change=v-prev
        cls='same' if round(change,2)==0 else 'bad' if (change<0)==(j<2) else ''
        icon=image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#106e70" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"><path d="{path}"/></svg>')
        parts.append(f'<article class="kpi"><div class="metrichead">{icon}{title}</div><div class="value">{v:{fmt}}{suffix}</div><span class="change {cls}">{change:+{fmt}}{unit}</span> <span class="prior">vs {prev:{fmt}}{"%" if j==2 else ""}</span></article>')
    markup('<div class="kpis">'+''.join(parts)+'</div>')

def comparison(b,label):
    portion=b[3]/b[1]
    ring=image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 168 168"><g fill="none" stroke-width="17" transform="rotate(-90 84 84)"><circle cx="84" cy="84" r="71" stroke="#11a79b"/><circle cx="84" cy="84" r="71" pathLength="100" stroke-dasharray="{100*portion} 100" stroke="#f8ae52"/></g></svg>')
    s=f'<section class="compare"><div class="charttitle">Delivery performance</div><div class="ring">{ring}<div><strong>{100*(1-portion):.1f}%</strong>On time</div></div>'
    for name,x,n,ink in [('On time',b[5],b[1]-b[3],'#11a79b'),('Late',b[4],b[3],'#f8ae52')]:
        v='N/A' if x is None else f'{x:.2f} ★'
        s+=f'<div class="legendrow"><span><i style="background:{ink}"></i>{name}</span><span>{int(n):,} orders</span><b>{v}</b></div>'
    markup(s+'</section>')

def regions(states):
    rows=''
    for c,n,r,l,bad in states[:5]:
        rows+=f'<tr><td><b>{c}</b></td><td>{n:,.0f}</td><td><span class="tinybar"><i style="width:{100*l/n}%"></i></span>{100*l/n:.1f}%</td><td>{r:.2f}</td></tr>'
    markup('<section class="surface"><div class="charttitle">Top states by order volume</div><table class="regions"><thead><tr><th>State</th><th>Orders</th><th>Late rate</th><th>Stars</th></tr></thead><tbody>'+rows+'</tbody></table></section>')

def insight(b,headline):
    if b[4] is not None and b[5] is not None:
        gap=b[5]-b[4]
        msg=f'Late deliveries averaged {abs(gap):.2f} stars '+('below' if gap>0 else 'above')+' on-time deliveries.' if abs(gap)>.005 else 'Both groups had similar average ratings.'
    else:msg='Select a month with both late and on-time orders to compare ratings.'
    markup(f'<div class="insight"><div class="flag">Monthly finding</div><h3>{headline}</h3><p>{msg}</p><div class="muted">Seller, product and route may also affect ratings. This comparison cannot establish cause.</div></div>')

