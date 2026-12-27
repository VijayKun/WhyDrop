"""WhyDrop product UI components. All metrics come directly from warehouse query results."""
import base64
import html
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


ALL_PAGES = [
    ('Overview', 'space_dashboard'),
    ('Order evidence', 'receipt_long'),
    ('What-if lab', 'tune'),
    ('AI analyst', 'auto_awesome'),
    ('Upload your data', 'upload_file'),
    ('Data & audit', 'verified_user'),
]

_NAV_GROUPS = [
    ('Investigate', ALL_PAGES[0:3]),
    ('Intelligence', ALL_PAGES[3:4]),
    ('Workspace', ALL_PAGES[4:6]),
]

_LEGACY_PAGES = {
    'AI report & chat': 'AI analyst',
    'SQL explorer': 'Data & audit',
    'Import CSV': 'Upload your data',
}


def _go(name):
    st.session_state.page = name


def _normalize_page():
    ss = st.session_state
    if ss.get('page') in _LEGACY_PAGES:
        ss.page = _LEGACY_PAGES[ss.page]
    ss.setdefault('page', 'Overview')
    return ss.page


def _restore_olist():
    import warehouse as w
    st.session_state.table = w.default
    st.session_state.page = 'Overview'


def nav():
    current = _normalize_page()
    idx = 0
    with st.container(key='navigation', gap=None):
        for group_label, items in _NAV_GROUPS:
            markup(f'<div class="sectionlabel">{group_label}</div>')
            for name, icon in items:
                st.button(
                    name,
                    icon=f':material/{icon}:',
                    width='stretch',
                    type='primary' if name == current else 'secondary',
                    key=f'nav{idx}',
                    on_click=_go,
                    args=(name,),
                )
                idx += 1
    return current


def mobile_header(engine, page, demo=True):
    """Sticky mobile-only app header with branding, active engine dot, and full 6-page menu popover."""
    mark = image(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
        '<path fill="#54e0cf" d="M20 1C14 11 1 19 3 29L15 16l6 6 10-9Z"/>'
        '<path fill="#e3fffc" d="m6 33 9-10 6 6 13-13C44 34 20 47 6 33Z"/>'
        '</svg>'
    )
    short_engine = 'Snowflake' if engine == 'Snowflake' else 'Local'
    with st.container(key='mobile_header'):
        c_brand, c_menu = st.columns([4.2, 1], vertical_alignment='center', gap='small')
        with c_brand:
            markup(
                f'<div class="m-brand">{mark}'
                f'<div><strong>WhyDrop</strong><span>{html.escape(page)} · <i></i>{short_engine}</span></div></div>'
            )
        with c_menu:
            with st.popover('☰', help='All pages'):
                for name, icon in ALL_PAGES:
                    st.button(
                        name,
                        icon=f':material/{icon}:',
                        width='stretch',
                        type='primary' if name == page else 'secondary',
                        key=f'mmenu_{name}',
                        on_click=_go,
                        args=(name,),
                    )
                if not demo:
                    st.divider()
                    st.button(
                        'Restore Olist dataset',
                        icon=':material/restart_alt:',
                        width='stretch',
                        key='mmenu_restore',
                        on_click=_restore_olist,
                    )


def mobile_bottom_nav(demo=True):
    """Fixed mobile-only bottom navigation bar reusing Streamlit buttons and session_state.page."""
    current = _normalize_page()
    primary_tabs = [
        ('Overview', 'Overview', 'space_dashboard'),
        ('Evidence', 'Order evidence', 'receipt_long'),
        ('What-if', 'What-if lab', 'tune'),
        ('AI', 'AI analyst', 'auto_awesome'),
    ]
    more_active = current in ('Upload your data', 'Data & audit')
    with st.container(key='mobile_bottom_nav'):
        cols = st.columns(5, gap='small')
        for col, (short_lbl, target, icon) in zip(cols[:4], primary_tabs):
            with col:
                st.button(
                    short_lbl,
                    icon=f':material/{icon}:',
                    width='stretch',
                    type='primary' if current == target else 'secondary',
                    key=f'mbnav_{target}',
                    on_click=_go,
                    args=(target,),
                )
        with cols[4]:
            with st.popover('More', width='stretch'):
                st.button(
                    'Upload your data',
                    icon=':material/upload_file:',
                    width='stretch',
                    type='primary' if current == 'Upload your data' else 'secondary',
                    key='mbmore_upload',
                    on_click=_go,
                    args=('Upload your data',),
                )
                st.button(
                    'Data & audit',
                    icon=':material/verified_user:',
                    width='stretch',
                    type='primary' if current == 'Data & audit' else 'secondary',
                    key='mbmore_audit',
                    on_click=_go,
                    args=('Data & audit',),
                )
                if not demo:
                    st.divider()
                    st.button(
                        'Restore Olist dataset',
                        icon=':material/restart_alt:',
                        width='stretch',
                        key='mbmore_restore',
                        on_click=_restore_olist,
                    )
    if more_active:
        markup('<span class="mnav-more-active" hidden></span>')


def metrics(months, i, rate):
    defs = [
        ('Average rating', lambda r: r[2], '.2f', '<small> / 5</small>', '', 2, 'M12 2 15 9 22 9 17 14 19 21 12 17 5 21 7 14 2 9 9 9Z'),
        ('Reviewed orders', lambda r: r[1], ',.0f', '', '', 0, 'M3 7 12 3 21 7V17L12 21 3 17Z M3 7 12 11 21 7M12 11V21'),
        ('Late deliveries', rate, '.1f', '%', ' pp', 1, 'M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 6V12L16 14'),
        ('Low ratings (1–2 ★)', lambda r: r[6], ',.0f', '', '', 0, 'M3 4H21V17H9L3 21Z M12 7V11M12 14V14.2'),
    ]
    parts = []
    for j, (title, fn, fmt, suffix, unit, decimals, path) in enumerate(defs):
        v, prev = fn(months[i]), fn(months[i - 1])
        change = round(v - prev, decimals)
        if change == 0:
            change = 0.0
        cls = 'same' if change == 0 else 'bad' if (change < 0) == (j < 2) else ''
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
    rounded_gap = round(gap_stars, 2)
    if rounded_gap == 0:
        rounded_gap = 0.0
    tone = 'drop' if rounded_gap < 0 else 'gain' if rounded_gap > 0 else 'flat'
    markup(
        f'<section class="hero {tone}">'
        f'<div><span class="hero-eyebrow">Executive brief · {period}</span>'
        f'<h2>{headline}</h2><p>{subline}</p></div>'
        f'<div class="hero-badge"><strong>{rounded_gap:+.2f} ★</strong><span>vs prior month</span></div>'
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
        if round(gap, 2) == 0:
            txt = 'Late and on-time orders had similar average ratings'
        else:
            txt = f'Late orders rated {abs(gap):.2f} ★ ' + ('lower' if gap > 0 else 'higher')
        s += f'<div class="gapnote">{txt}</div>'
    markup(s + '</div></section>')


def regions(states):
    top = sorted(states, key=lambda r: (-r[3], -r[1], r[0]))[:5]
    rows = ''
    for c, n, r, l, bad in top:
        pct = 100 * l / n if n else 0
        bar_cls = 'latehigh' if pct >= 25 else 'latebar'
        rows += (
            f'<tr><td><b>{html.escape(str(c))}</b></td><td>{n:,.0f}</td><td>{l:,.0f}</td>'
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
            if round(gap, 2) != 0
            else 'Both groups had similar average ratings.'
        )
    else:
        msg = 'Select a month with both late and on-time orders to compare ratings.'
    markup(
        f'<div class="insight"><div class="flag">Key finding</div><h3>{headline}</h3>'
        f'<p>{msg}</p>'
        f'<div class="muted">Seller, product and route mix may also influence ratings. This comparison highlights an association to investigate first.</div></div>'
    )


def ai_hero(period, headline, subline, gap_stars, order_count, state_count, engine):
    rounded_gap = round(gap_stars, 2)
    if rounded_gap == 0:
        rounded_gap = 0.0
    tone = 'drop' if rounded_gap < 0 else 'gain' if rounded_gap > 0 else 'flat'
    markup(
        f'<section class="hero {tone}">'
        f'<div><span class="hero-eyebrow">AI analyst · Google Gemini</span>'
        f'<h2>{html.escape(headline)}</h2><p>{html.escape(subline)}</p>'
        f'<div class="ai-pills">'
        f'<span class="ai-pill"><i></i>Aggregate only</span>'
        f'<span class="ai-pill">No order IDs or PII</span>'
        f'<span class="ai-pill">{order_count:,} orders · {state_count} states</span>'
        f'<span class="ai-pill">Source: {html.escape(engine)}</span>'
        f'</div></div>'
        f'<div class="hero-badge"><strong>{rounded_gap:+.2f} ★</strong><span>{html.escape(period)}</span></div>'
        f'</section>'
    )


def ai_stage_heading(title, subtitle, compact=False):
    cls = 'ai-stage-head compact' if compact else 'ai-stage-head'
    markup(
        f'<div class="{cls}">'
        f'<h2>{html.escape(title)}</h2>'
        f'<p>{html.escape(subtitle)}</p>'
        f'</div>'
    )


def ai_composer_note(engine, order_count, state_count):
    markup(
        '<div class="ai-composer-note">'
        f'<span><i></i>Aggregate metrics only</span>'
        f'<span>·</span><span>No order IDs or PII</span>'
        f'<span>·</span><span>{order_count:,} orders · {state_count} states · {html.escape(engine)}</span>'
        '</div>'
    )


def ai_context_card(selected_label, b, prev_month, top_state, engine):
    late_rate = (100 * b[3] / b[1]) if b[1] else 0.0
    gap = (b[5] - b[4]) if None not in (b[4], b[5]) else None
    gap_txt = f'{gap:.2f} ★' if gap is not None else 'N/A'
    gap_sub = 'on-time minus late' if gap is not None else 'need both groups'
    top_txt = f'{html.escape(str(top_state[0]))}' if top_state else '—'
    top_sub = f'{int(top_state[3]):,} late ({100 * top_state[3] / top_state[1]:.1f}%)' if top_state and top_state[1] else 'no late orders'
    delta_stars = round(b[2] - prev_month[2], 2)
    if delta_stars == 0:
        delta_stars = 0.0
    markup(
        '<section class="surface ai-ctx">'
        '<div class="charttitle">Live context sent to AI</div>'
        f'<div class="muted">{html.escape(selected_label)} · grounded in {html.escape(engine)}</div>'
        '<div class="ai-ctx-grid">'
        f'<div class="ai-ctx-item"><span>Avg rating</span><strong>{b[2]:.2f} ★</strong><small>{delta_stars:+.2f} vs prior</small></div>'
        f'<div class="ai-ctx-item"><span>Late rate</span><strong>{late_rate:.1f}%</strong><small>{int(b[3]):,} of {int(b[1]):,}</small></div>'
        f'<div class="ai-ctx-item"><span>Rating gap</span><strong>{gap_txt}</strong><small>{gap_sub}</small></div>'
        f'<div class="ai-ctx-item"><span>Top late state</span><strong>{top_txt}</strong><small>{top_sub}</small></div>'
        '</div>'
        '</section>'
    )


def ai_brief_card(period, text, model, engine):
    labels = ['Findings', 'Possible explanation', 'Limitations', 'One measurable next step', 'Next step']
    sections = []
    current_title = None
    current_lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched = None
        for lbl in labels:
            if line.lower().startswith(lbl.lower() + ':'):
                matched = (lbl, line[len(lbl) + 1 :].strip())
                break
        if matched:
            if current_title is not None or current_lines:
                sections.append((current_title, ' '.join(current_lines)))
            current_title, rest = matched
            current_lines = [rest] if rest else []
        else:
            current_lines.append(line)
    if current_title is not None or current_lines:
        sections.append((current_title, ' '.join(current_lines)))

    if len(sections) >= 2 and all(t for t, _ in sections):
        body = ''.join(
            f'<div class="ai-brief-sec"><span>{html.escape(t)}</span><p>{html.escape(c)}</p></div>'
            for t, c in sections
        )
    else:
        body = f'<div class="response">{html.escape(text)}</div>'

    markup(
        '<section class="ai-brief-card">'
        '<div class="ai-brief-head">'
        '<div><span class="flag">Executive brief</span><h3>AI investigation summary</h3></div>'
        f'<span class="ai-period-tag">{html.escape(period)}</span>'
        '</div>'
        f'{body}'
        f'<div class="ai-meta"><span>Model: {html.escape(model)}</span><span>Engine: {html.escape(engine)}</span><span>Aggregate data only</span></div>'
        '</section>'
    )


def ai_message(item):
    markup(
        '<div class="ai-turn">'
        f'<div class="ai-msg-user"><span class="ai-role">You</span><p>{html.escape(item["q"])}</p></div>'
        '<div class="ai-msg-bot">'
        '<div class="ai-bot-head"><span class="ai-role bot">WhyDrop AI</span>'
        f'<span class="ai-meta-pill">{html.escape(item["mode"])}</span>'
        f'<span class="ai-time">{html.escape(item["time"])}</span></div>'
        f'<div class="response">{html.escape(item["a"])}</div>'
        f'<div class="ai-meta"><span>{html.escape(item["model"])}</span><span>{html.escape(item["engine"])}</span></div>'
        '</div></div>'
    )


def ai_empty_state():
    markup(
        '<div class="ai-empty">'
        '<div class="ai-empty-icon">✦</div>'
        '<strong>Start an investigation</strong>'
        '<p>Pick a suggested prompt above, type your own question, or generate a structured executive brief backed by verified monthly and state aggregates.</p>'
        '</div>'
    )


def workflow_cards(total_orders=None, engine=None):
    orders_text = f'{total_orders:,} orders' if total_orders is not None else 'your order history'
    engine_text = f'verified {engine} metrics' if engine else 'verified warehouse metrics'
    markup(
        '<div class="workflow-head">Guided investigation workflow</div>'
        '<div class="workflow-grid">'
        f'<div class="wf-card"><span>01</span><strong>Inspect delay impact</strong><p>Compare monthly ratings and late-order trends across {orders_text}.</p></div>'
        '<div class="wf-card"><span>02</span><strong>Review regional hotspots</strong><p>Find the states with the highest late counts and lowest star averages.</p></div>'
        '<div class="wf-card"><span>03</span><strong>Simulate recovery</strong><p>Test how improving on-time delivery could lift your overall rating.</p></div>'
        f'<div class="wf-card"><span>04</span><strong>Brief stakeholders</strong><p>Generate concise AI recommendations backed by {html.escape(engine_text)}.</p></div>'
        '</div>'
    )
