"""WhyDrop product UI components. All metrics come directly from warehouse query results."""
import base64
from pathlib import Path
import streamlit as st


def markup(text):
    st.markdown(text, unsafe_allow_html=True)


def image(svg, css=''):
    src = base64.b64encode(svg.encode()).decode()
    return f'<img alt="" class="{css}" src="data:image/svg+xml;base64,{src}">'


def styles():
    markup('<style>' + Path(__file__).with_name('dashboard.css').read_text(encoding='utf8') + '</style>')


def logo():
    mark = image(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
        '<path fill="#54e0cf" d="M20 1C14 11 1 19 3 29L15 16l6 6 10-9Z"/>'
        '<path fill="#e3fffc" d="m6 33 9-10 6 6 13-13C44 34 20 47 6 33Z"/>'
        '</svg>'
    )
    markup(f'<div class="brand">{mark}<div>WhyDrop<small>Delivery Intelligence</small></div></div>')


def nav():
    groups = [
        (
            'Investigate',
            [
                ('Overview', 'space_dashboard'),
                ('Order evidence', 'receipt_long'),
                ('What-if lab', 'tune'),
            ],
        ),
        (
            'Intelligence',
            [
                ('AI analyst', 'auto_awesome'),
            ],
        ),
        (
            'Workspace',
            [
                ('Data & audit', 'verified_user'),
            ],
        ),
    ]
    ss = st.session_state
    # Normalize legacy page names seamlessly
    legacy = {'AI report & chat': 'AI analyst', 'SQL explorer': 'Data & audit'}
    if ss.get('page') in legacy:
        ss.page = legacy[ss.page]
    ss.setdefault('page', 'Overview')

    def go(name):
        ss.page = name

    idx = 0
    with st.container(key='navigation', gap=None):
        for group_label, items in groups:
            markup(f'<div class="sectionlabel">{group_label}</div>')
            for name, icon in items:
                st.button(
                    name,
                    icon=f':material/{icon}:',
                    width='stretch',
                    type='primary' if name == ss.page else 'secondary',
                    key=f'nav{idx}',
                    on_click=go,
                    args=(name,),
                )
                idx += 1
    return ss.page


def metrics(months, i, rate):
    defs = [
        ('Average rating', lambda r: r[2], '.2f', '<small> / 5</small>', '', 'M12 2 15 9 22 9 17 14 19 21 12 17 5 21 7 14 2 9 9 9Z'),
        ('Reviewed orders', lambda r: r[1], ',.0f', '', '', 'M3 7 12 3 21 7V17L12 21 3 17Z M3 7 12 11 21 7M12 11V21'),
        ('Late deliveries', rate, '.1f', '%', ' pp', 'M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 6V12L16 14'),
        ('Low ratings (1–2 ★)', lambda r: r[6], ',.0f', '', '', 'M3 4H21V17H9L3 21Z M12 7V11M12 14V14.2'),
    ]
    parts = []
    for j, (title, fn, fmt, suffix, unit, path) in enumerate(defs):
        v, prev = fn(months[i]), fn(months[i - 1])
        change = v - prev
        cls = 'same' if round(change, 2) == 0 else 'bad' if (change < 0) == (j < 2) else ''
        icon = image(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#106e70" '
            f'stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"><path d="{path}"/></svg>'
        )
        parts.append(
            f'<article class="kpi"><div class="metrichead">{icon}{title}</div>'
            f'<div class="value">{v:{fmt}}{suffix}</div>'
            f'<span class="change {cls}">{change:+{fmt}}{unit}</span> '
            f'<span class="prior">vs {prev:{fmt}}{"%" if j == 2 else ""}</span></article>'
        )
    markup('<div class="kpis">' + ''.join(parts) + '</div>')


def hero(period, headline, subline, gap_stars):
    tone = 'drop' if gap_stars < -0.005 else 'gain' if gap_stars > 0.005 else 'flat'
    markup(
        f'<section class="hero {tone}">'
        f'<div><span class="hero-eyebrow">Executive brief · {period}</span>'
        f'<h2>{headline}</h2><p>{subline}</p></div>'
        f'<div class="hero-badge"><strong>{gap_stars:+.2f} ★</strong><span>vs prior month</span></div>'
        f'</section>'
    )


def comparison(b, label):
    total = b[1] or 1
    portion = b[3] / total
    ring = image(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 168 168">'
        f'<g fill="none" stroke-width="17" transform="rotate(-90 84 84)">'
        f'<circle cx="84" cy="84" r="71" stroke="#11a79b"/>'
        f'<circle cx="84" cy="84" r="71" pathLength="100" stroke-dasharray="{100 * portion:.2f} 100" stroke="#f8ae52"/>'
        f'</g></svg>'
    )
    s = (
        f'<section class="compare">'
        f'<div><div class="charttitle">Delivery performance</div><div class="muted">{label} · {int(b[1]):,} orders</div></div>'
        f'<div class="ring">{ring}<div><strong>{100 * (1 - portion):.1f}%</strong>On time</div></div><div>'
    )
    for name, x, n, ink in [('On time', b[5], b[1] - b[3], '#11a79b'), ('Late', b[4], b[3], '#f8ae52')]:
        v = 'N/A' if x is None else f'{x:.2f} ★'
        s += f'<div class="legendrow"><span><i style="background:{ink}"></i>{name}</span><span>{int(n):,} orders</span><b>{v}</b></div>'
    if b[4] is not None and b[5] is not None:
        gap = b[5] - b[4]
        txt = f'Late orders rated {abs(gap):.2f} ★ ' + ('lower' if gap >= 0 else 'higher')
        s += f'<div class="gapnote">{txt}</div>'
    markup(s + '</div></section>')


def regions(states):
    top = sorted(states, key=lambda r: (-r[3], -r[1], r[0]))[:5]
    rows = ''
    for c, n, r, l, bad in top:
        pct = 100 * l / n if n else 0
        bar_cls = 'latehigh' if pct >= 25 else 'latebar'
        rows += (
            f'<tr><td><b>{c}</b></td><td>{n:,.0f}</td><td>{l:,.0f}</td>'
            f'<td><span class="tinybar"><i class="{bar_cls}" style="width:{min(100, pct):.1f}%"></i></span>{pct:.1f}%</td>'
            f'<td>{r:.2f}</td></tr>'
        )
    markup(
        '<section class="surface">'
        '<div class="charttitle">States with most late orders</div>'
        '<div class="muted">Top 5 ranked by late order count · open Order evidence for all regions</div>'
        '<table class="regions"><thead><tr><th>State</th><th>Orders</th><th>Late</th><th>Late rate</th><th>Stars</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></section>'
    )


def insight(b, headline):
    if b[4] is not None and b[5] is not None:
        gap = b[5] - b[4]
        msg = (
            f'Late deliveries averaged {abs(gap):.2f} stars ' + ('below' if gap > 0 else 'above') + ' on-time deliveries.'
            if abs(gap) > 0.005
            else 'Both groups had similar average ratings.'
        )
    else:
        msg = 'Select a month with both late and on-time orders to compare ratings.'
    markup(
        f'<div class="insight"><div class="flag">Key finding</div><h3>{headline}</h3>'
        f'<p>{msg}</p>'
        f'<div class="muted">Seller, product and route mix may also influence ratings. This comparison highlights an association to investigate first.</div></div>'
    )


def workflow_cards():
    markup(
        '<div class="workflow-head">Guided investigation workflow</div>'
        '<div class="workflow-grid">'
        '<div class="wf-card"><span>01</span><strong>Inspect delay impact</strong><p>Compare monthly ratings and late-order trends across 52k+ orders.</p></div>'
        '<div class="wf-card"><span>02</span><strong>Review regional hotspots</strong><p>Find the states with the highest late counts and lowest star averages.</p></div>'
        '<div class="wf-card"><span>03</span><strong>Simulate recovery</strong><p>Test how improving on-time delivery could lift your overall rating.</p></div>'
        '<div class="wf-card"><span>04</span><strong>Brief stakeholders</strong><p>Generate concise AI recommendations backed by verified cloud metrics.</p></div>'
        '</div>'
    )
