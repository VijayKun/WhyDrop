import base64
import html
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st
import warehouse as w

st.set_page_config(
    page_title='WhyDrop · Delivery Intelligence',
    page_icon='📉',
    layout='wide',
    initial_sidebar_state='auto',
)
import design as ui

ui.styles()
ss = st.session_state
hosted = getattr(w, 'preview', False)
if not hosted and (not hasattr(w, 'default') or w.db is None):
    import sqlite3
    w.local = True
    w.db = sqlite3.connect(':memory:', check_same_thread=False)
    w.default = w.upload((w.ROOT / 'olist.csv').read_bytes(), True)
if 'table' not in ss:
    ss.table = w.default
if hosted and 'live_db' not in ss:
    try:
        if not w.allowed('login', 35):
            raise RuntimeError('Rate limit reached')
        ss.live_db = w.service()
    except Exception:
        st.error('Snowflake is busy. Retry in a minute.')
        if st.button('Retry connection'):
            st.rerun()
        st.stop()

engine = 'Snowflake' if hosted or not w.local else 'SQLite · offline'
demo = ss.table == w.default
origin = 'Olist · Brazil' if demo else 'Imported orders'


def download(label, content, filename):
    if not hosted:
        return st.download_button(label, content, filename, width='content')
    payload = base64.b64encode(content if isinstance(content, bytes) else content.encode()).decode()
    st.markdown(
        f'<a download="{filename}" href="data:application/octet-stream;base64,{payload}">{label}</a>',
        unsafe_allow_html=True,
    )


def sidebar_footer():
    st.divider()
    st.markdown('**Team FrostByte**')
    st.markdown('[Olist Dataset ↗](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [GitHub ↗](https://github.com/VijayKun/WhyDrop)')


with st.sidebar:
    ui.logo()
    page = ui.nav()
    ui.markup(f'<div class="sourcebox"><i></i>{origin}<small>Connected to {engine}</small></div>')
    if st.button('Upload your data', icon=':material/upload_file:', type='primary', width='stretch'):
        ss.page = 'Import CSV'
        st.rerun()
    st.caption('Analyze any business CSV with instant reports & AI.')
    if not demo and st.button('Restore Olist dataset', icon=':material/restart_alt:', width='stretch'):
        ss.table = w.default
        ss.page = 'Overview'
        st.rerun()
    sidebar_footer()


if page == 'Import CSV':
    ui.markup(f'<div class="crumb">WhyDrop　 /　 Workspace　 /　 Upload your data<span class="status"><i></i>{engine}</span></div>')
    ui.markup(
        '<section class="hero">'
        '<div><span class="hero-eyebrow">Bring your own data</span>'
        '<h2>Analyze your own business orders</h2>'
        '<p>Upload a CSV and WhyDrop instantly calculates rating drops, late-delivery impact, regional hotspots, What-if simulations, and AI executive reports.</p></div>'
        '<div class="hero-badge"><strong>3 MB</strong><span>CSV max size</span></div>'
        '</section>'
    )
    ui.markup(
        '<div class="upload-steps">'
        '<div class="upload-step"><span>01</span><strong>Upload orders CSV</strong><p>Use your own exported orders or test with our ready-made sample file.</p></div>'
        '<div class="upload-step"><span>02</span><strong>Automatic validation</strong><p>We verify headers, dates, unique order IDs, amounts, delay flags, and ratings.</p></div>'
        '<div class="upload-step"><span>03</span><strong>Reports & AI analyst</strong><p>Explore trends, simulate improvements, and ask Gemini questions about your data.</p></div>'
        '</div>'
    )
    up_left, up_right = st.columns([1.35, 1], gap='large')
    raw = b''
    valid_rows = None
    validation_error = None
    with up_left:
        st.markdown('#### Upload & submit orders CSV')
        st.caption('UTF-8 CSV · Maximum 3 MB enforced · Non-sensitive order records only.')
        file = st.file_uploader('Drag and drop your orders CSV here', type='csv', label_visibility='collapsed')
        raw = file.getvalue() if file else b''
        if raw:
            try:
                if len(raw) > 3000000:
                    raise ValueError('File exceeds the 3 MB limit. Trim it and upload again.')
                valid_rows = w.validate(raw)
            except Exception as exc:
                validation_error = str(exc) if isinstance(exc, ValueError) else 'Invalid CSV format. Compare your headers with the sample file.'
        if validation_error:
            st.error(validation_error)
        if valid_rows is not None:
            month_count = len({r[1][:7] for r in valid_rows})
            ui.markup(f'<div class="upload-ok">✓ Verified {len(valid_rows):,} unique orders across {month_count} months — ready to analyze!</div>')
        else:
            st.caption('Choose a valid CSV file above, then click **Submit & analyze data**.')
        submit_btn = st.button(
            'Submit & analyze data',
            icon=':material/analytics:',
            type='primary',
            width='stretch',
            disabled=(valid_rows is None),
        )
        if submit_btn and valid_rows is not None:
            try:
                if hosted and not w.allowed('imports', 12):
                    raise ValueError('Import limit reached. Retry in one minute.')
                with st.spinner('Building your analytics workspace…'):
                    ss.table = w.upload(raw, connection=ss.get('live_db'))
            except Exception as e:
                st.error(str(e) if isinstance(e, ValueError) else 'Could not load the file. Check the connection and retry.')
            else:
                ss.page = 'Overview'
                st.rerun()
        st.write('')
        if st.button('Try instantly with sample dataset', icon=':material/bolt:', width='stretch'):
            try:
                if hosted and not w.allowed('imports', 12):
                    raise ValueError('Import limit reached. Retry in one minute.')
                with st.spinner('Loading sample dataset…'):
                    ss.table = w.upload((w.ROOT / 'example_olist.csv').read_bytes(), connection=ss.get('live_db'))
            except Exception as e:
                st.error(str(e) if isinstance(e, ValueError) else 'Could not load the sample file.')
            else:
                ss.page = 'Overview'
                st.rerun()
    with up_right:
        ui.markup(
            '<section class="surface">'
            '<div class="charttitle">Required CSV columns</div>'
            '<div class="muted">Include at least two calendar months so WhyDrop can compare changes.</div>'
            '<table class="format-table"><thead><tr><th>Column</th><th>Format</th></tr></thead><tbody>'
            '<tr><td><b>order_id</b></td><td>Unique ID (letters, numbers, - or _)</td></tr>'
            '<tr><td><b>purchase_date</b></td><td>YYYY-MM-DD</td></tr>'
            '<tr><td><b>state</b></td><td>Two uppercase letters (e.g. SP, RJ)</td></tr>'
            '<tr><td><b>payment_brl</b></td><td>Order value (e.g. 149.90)</td></tr>'
            '<tr><td><b>late</b></td><td>0 (on time) or 1 (late)</td></tr>'
            '<tr><td><b>rating</b></td><td>1 to 5 stars</td></tr>'
            '</tbody></table></section>'
        )
        st.write('')
        download('Download sample CSV', (w.ROOT / 'example_olist.csv').read_bytes(), 'sample.csv')
    if valid_rows is not None:
        st.markdown('#### Data preview (first 8 rows)')
        st.dataframe(
            pd.DataFrame(valid_rows[:8], columns=['Order ID', 'Purchase Date', 'State', 'Payment (BRL)', 'Late', 'Rating']),
            hide_index=True,
            width='stretch',
        )
    st.stop()


t = ss.table
audit_log = []


def rawquery(sql, params, mode, _connection, scope):
    with w.lock:
        cur = _connection.cursor()
        cur.execute(sql, params)
        return cur.fetchall(), getattr(cur, 'sfqid', None)


query = st.cache_data(ttl=900, show_spinner=False)(rawquery)


def run(job_name, sql, params=()):
    try:
        conn = ss.live_db if hosted else w.db
        if not demo:
            rows, qid = rawquery(sql, params, engine, conn, None)
        else:
            rows, qid = query(sql, params, engine, conn, None)
    except Exception:
        if not hosted:
            raise
        st.error('Analysis temporarily unavailable. Reload the page and retry.')
        st.stop()
    audit_log.append((job_name, params[0] if params else 'All months', len(rows), qid))
    return rows


month_expr = 'SUBSTR(purchase_date,1,7)'
months_raw = run(
    'Monthly ratings & delays',
    f"""WITH stats AS (
 SELECT {month_expr} AS ym, COUNT(*) AS n,
 AVG(1.0*rating) AS stars, SUM(late) AS delays,
 AVG(CASE WHEN late=1 THEN rating*1.0 END) AS late_avg,
 AVG(CASE WHEN late=0 THEN rating*1.0 END) AS prompt_avg,
 SUM(CASE WHEN rating<=2 THEN 1 ELSE 0 END) AS low_count,
 SUM(payment_brl) AS paid FROM {t} GROUP BY 1)
 SELECT *,stars-LAG(stars) OVER (ORDER BY ym) AS change_stars FROM stats ORDER BY ym""",
)


def clean(rows):
    return [[float(x) if x is not None and not isinstance(x, str) else x for x in r] for r in rows]


months = clean(months_raw)
total_orders = int(sum(r[1] for r in months))


def label(m):
    return datetime.strptime(m, '%Y-%m').strftime('%b %Y')


options = [r[0] for r in months[1:]]
section_name = {
    'Overview': 'Investigate',
    'Order evidence': 'Investigate',
    'What-if lab': 'Investigate',
    'AI analyst': 'Intelligence',
    'Data & audit': 'Workspace',
}[page]
ui.markup(f'<div class="crumb">WhyDrop　 /　 {section_name}　 /　 {page}<span class="status"><i></i>{engine}</span></div>')

heading, periodfilter = st.columns([3, 1], vertical_alignment='center')
with periodfilter:
    default_idx = options.index('2018-03') if demo and '2018-03' in options else len(options) - 1
    selected = st.selectbox('Reporting month', options, index=default_idx, format_func=label, key='month' + t)
i = options.index(selected) + 1
a, b = months[i - 1 : i + 1]
period = label(a[0]) + ' → ' + label(b[0])
rate = lambda r: (100 * r[3] / r[1]) if r[1] else 0.0
gap = b[2] - a[2]

states = clean(
    run(
        'Regional performance breakdown',
        f"""SELECT state, COUNT(*), AVG(rating*1.0), SUM(late),
 SUM(CASE WHEN rating<=2 THEN 1 ELSE 0 END)
 FROM {t} WHERE {month_expr}=? GROUP BY state ORDER BY 2 DESC,1""",
        (selected,),
    )
)
evidence = run(
    'Order-level evidence sample',
    f"""SELECT order_id,purchase_date,state,payment_brl,late,rating FROM {t}
 WHERE {month_expr}=? ORDER BY rating, late DESC, order_id LIMIT 100""",
    (selected,),
)

direction = 'fell' if gap < 0 else 'rose'
headline = f'Ratings {direction} {abs(gap):.2f} stars' if abs(gap) > 0.0049 else 'Ratings held steady'

with heading:
    title = {
        'Overview': 'Executive overview',
        'What-if lab': 'Delivery simulator',
        'AI analyst': 'AI analyst',
        'Order evidence': 'Order evidence',
        'Data & audit': 'Data & audit',
    }[page]
    ui.markup(f'<h1>{title}</h1><div class="subtitle">{origin} · {label(selected)} compared with {label(a[0])} · {int(b[1]):,} reviewed orders</div>')


if page == 'Overview':
    late_diff = rate(b) - rate(a)
    hero_sub = (
        f'Late deliveries shifted from {rate(a):.1f}% to {rate(b):.1f}% ({late_diff:+.1f} pp) across '
        f'{int(b[1]):,} reviewed orders ({int(b[1] - a[1]):+,} vs {label(a[0])}).'
    )
    ui.hero(period, headline, hero_sub, gap)
    act1, act2, act3, act4 = st.columns(4)
    if act1.button('Inspect orders', icon=':material/receipt_long:', type='primary', width='stretch'):
        ss.page = 'Order evidence'
        st.rerun()
    if act2.button('Simulate fix', icon=':material/tune:', width='stretch'):
        ss.page = 'What-if lab'
        st.rerun()
    if act3.button('Ask AI', icon=':material/auto_awesome:', width='stretch'):
        ss.page = 'AI analyst'
        st.rerun()
    if act4.button('Upload your data', icon=':material/upload_file:', width='stretch'):
        ss.page = 'Import CSV'
        st.rerun()

    ui.metrics(months, i, rate)
    left, right = st.columns([1.85, 1])
    with left, st.container(key='trend'):
        ui.markup('<div class="charttitle">Customer rating trend</div><div class="muted">Monthly average stars · ' + label(months[0][0]) + ' – ' + label(months[-1][0]) + '</div>')
        df = pd.DataFrame({'Month': [label(r[0]) for r in months], 'Stars': [r[2] for r in months], 'Late %': [rate(r) for r in months]})
        low = max(1.0, float(df.Stars.min()) - 0.16)
        high = min(5.0, float(df.Stars.max()) + 0.10)
        labels = list(df.Month)
        prev_star = months[i - 1][2] if i > 0 else b[2]
        next_star = months[i + 1][2] if i + 1 < len(months) else b[2]
        label_dy = 20 if b[2] <= min(prev_star, next_star) else -17
        graph = alt.Chart(df).encode(
            x=alt.X(
                'Month:O',
                title=None,
                sort=labels,
                axis=alt.Axis(
                    labelAngle=0,
                    labelExpr="substring(datum.label,0,3)" if len({x[-4:] for x in labels}) == 1 else "datum.label",
                    labelOverlap=True,
                ),
            ),
            y=alt.Y('Stars:Q', scale=alt.Scale(domain=[low, high]), title=None, axis=alt.Axis(tickCount=5, format='.1f')),
            tooltip=['Month', alt.Tooltip('Stars', format='.2f'), alt.Tooltip('Late %', format='.1f')],
        )
        focus = graph.transform_filter(alt.datum.Month == label(selected))
        plot = (
            graph.mark_area(color='#dff6f1').encode(y2=alt.Y2(datum=low))
            + graph.mark_line(point=alt.OverlayMarkDef(size=48, filled=True, fill='white', stroke='#079489'), color='#079489', strokeWidth=3)
            + focus.mark_circle(size=135, color='#075e59', opacity=1)
            + focus.mark_text(dy=label_dy, fontWeight='bold', fontSize=13, color='#075e59').encode(text=alt.Text('Stars:Q', format='.2f'))
        )
        st.altair_chart(
            plot.properties(height=252, background='#ffffff')
            .configure_view(stroke=None)
            .configure_axis(domain=False, ticks=False, gridColor='#e8edf6', labelColor='#50637e', labelPadding=9),
            width='stretch',
            theme=None,
        )
    with right:
        ui.comparison(b, label(selected))

    table, story = st.columns([1.85, 1])
    with table:
        ui.regions(states)
        st.button('View all states & orders', icon=':material/arrow_forward:', on_click=lambda: ss.update(page='Order evidence'), width='content')
    with story:
        ui.insight(b, headline)
        st.button('Open delivery simulator', icon=':material/tune:', on_click=lambda: ss.update(page='What-if lab'), width='stretch')

    ui.workflow_cards()
    st.caption(
        f'{total_orders:,} verified orders in this workspace · pp = percentage points · '
        + ('Each order uses its latest review and compares actual vs. estimated delivery date.' if demo else 'Each uploaded row represents one rated order.')
    )

elif page == 'What-if lab':
    st.write('Estimate how your average customer rating could improve if a share of late orders were delivered on time.')
    if None in (b[4], b[5]) or b[1] == 0:
        st.warning('This month needs both late and on-time orders to run a simulation. Select a different reporting month.')
    else:
        slider_key = f'whatif_share_{t}_{selected}'
        if slider_key not in ss:
            ss[slider_key] = 50
        pcols = st.columns(4)
        for col, preset in zip(pcols, (25, 50, 75, 100)):
            if col.button(
                f'Fix {preset}% of late orders',
                key=f'preset_{preset}_{t}_{selected}',
                width='stretch',
                type='primary' if ss[slider_key] == preset else 'secondary',
            ):
                ss[slider_key] = preset
                st.rerun()
        share = st.slider('Share of late orders delivered on time (%)', 0, 100, step=5, key=slider_key)
        n = round(b[3] * share / 100)
        projected = b[2] + n * (b[5] - b[4]) / b[1]
        lift = projected - b[2]
        remaining_late = int(b[3] - n)
        new_late_rate = 100 * remaining_late / b[1]
        ui.markup(
            f'<div class="panel"><small>Projected average rating　 /　 {label(selected)}</small>'
            f'<b>{projected:.2f} ★</b>'
            f'<small>{lift:+.2f} stars vs current {b[2]:.2f} ★ · {n:,} of {int(b[3]):,} late orders moved on time</small></div>'
        )
        ui.markup(
            f'<div class="whatif-grid">'
            f'<div class="whatif-stat"><span>Orders improved</span><strong>{n:,}</strong></div>'
            f'<div class="whatif-stat"><span>New late rate</span><strong>{new_late_rate:.1f}% <small style="font-size:13px;color:#52647a">({remaining_late:,} remaining)</small></strong></div>'
            f'<div class="whatif-stat"><span>Rating lift</span><strong>{lift:+.2f} ★</strong></div>'
            f'</div>'
        )
        cmp_df = pd.DataFrame(
            {
                'Scenario': [f'Current ({label(selected)})', f'Simulated ({share}% improved)', 'On-time benchmark'],
                'Stars': [round(b[2], 3), round(projected, 3), round(b[5], 3)],
                'Color': ['#64748b', '#079489', '#11a79b'],
            }
        )
        bars = (
            alt.Chart(cmp_df)
            .mark_bar(cornerRadiusEnd=6, height=30)
            .encode(
                y=alt.Y('Scenario:N', title=None, sort=None),
                x=alt.X('Stars:Q', scale=alt.Scale(domain=[0, 5.3]), title='Average rating (out of 5)', axis=alt.Axis(values=[0, 1, 2, 3, 4, 5], format='.0f')),
                color=alt.Color('Color:N', scale=None, legend=None),
                tooltip=['Scenario', alt.Tooltip('Stars:Q', format='.2f')],
            )
        )
        bar_labels = bars.mark_text(align='left', dx=6, fontWeight='bold', color='#16273b').encode(text=alt.Text('Stars:Q', format='.2f'))
        st.altair_chart(
            (bars + bar_labels).properties(height=165, background='#ffffff').configure_view(stroke=None).configure_axis(domain=False, ticks=False, gridColor='#e8edf6', labelColor='#50637e'),
            width='stretch',
            theme=None,
        )
        st.caption(
            f'Method: each moved order is assigned the observed on-time average ({b[5]:.2f} ★) instead of the late average ({b[4]:.2f} ★). '
            'Order volume and all other ratings stay fixed. Treat this as a scenario estimate, not a causal forecast.'
        )
        download(
            'Export scenario summary',
            f'WhyDrop Scenario Summary\nPeriod: {period}\nLate orders improved: {n} of {int(b[3])} ({share}%)\nCurrent rating: {b[2]:.2f} stars\nProjected rating: {projected:.2f} stars ({lift:+.2f})\nNew late rate: {new_late_rate:.1f}%\n',
            'whydrop-scenario.txt',
        )

elif page == 'AI analyst':
    ui.insight(b, headline)
    st.subheader('Ask WhyDrop AI')
    st.caption('Powered by Google Gemini using verified aggregate monthly and state metrics only. No customer or order identifiers are ever sent.')
    consent = demo or st.checkbox('Send this imported dataset’s aggregate summaries to Google for this request.', key='consent' + t)
    key = t + selected
    st.caption('Suggested questions')
    quick = [
        f'Which state should we investigate first in {label(selected)}, and why?',
        f'Compare late vs on-time ratings ({label(selected)}).',
        'Give one measurable action to test next.',
    ]
    qcols = st.columns(3)
    clicked_prompt = None
    for idx, (col, qp) in enumerate(zip(qcols, quick)):
        if col.button(qp, key=f'qp_{idx}_{selected}', width='stretch', disabled=not consent):
            clicked_prompt = qp
    question = st.text_input(
        'Ask a custom question',
        placeholder=f'How did late orders compare with on-time orders in {label(selected)}?',
        max_chars=500,
    )
    x, y = st.columns(2)
    gen = x.button('Generate executive brief', type='primary', disabled=not consent, width='stretch')
    chat = y.button('Ask question', disabled=not (question.strip() and consent), width='stretch')
    if hosted and (gen or chat or clicked_prompt) and not w.allowed('ai', 15):
        st.warning('AI usage limit reached. Try again in one minute.')
        st.stop()
    if gen or chat or clicked_prompt:
        asked = clicked_prompt if clicked_prompt else question.strip()
        prompt = (
            'Write a short executive investigation with Findings, Possible explanation, Limitations, and One measurable next step. '
            'Compare the two selected months and quantify the late and on-time rating gap. Use under 140 words.'
            if gen
            else asked
        )

        def fmt_month(r):
            return {
                'month': r[0],
                'reviewed_orders': int(r[1]),
                'avg_stars': round(r[2], 2),
                'late_orders': int(r[3]),
                'late_rate_pct': round(100 * r[3] / r[1], 1) if r[1] else 0.0,
                'on_time_orders': int(r[1] - r[3]),
                'late_avg_stars': round(r[4], 2) if r[4] is not None else None,
                'on_time_avg_stars': round(r[5], 2) if r[5] is not None else None,
                'rating_gap_stars': round(r[5] - r[4], 2) if None not in (r[4], r[5]) else None,
                'low_rating_1_2_count': int(r[6]),
                'payments_brl': round(r[7], 2),
            }

        ranked_states = sorted(states, key=lambda s: (-s[3], -s[1], s[0]))
        facts = {
            'period': period,
            'source': engine,
            'previous_month': fmt_month(a),
            'selected_month': fmt_month(b),
            'all_months': [fmt_month(r) for r in months],
            'state_summaries_ranked_by_late_orders': [
                {
                    'state': s[0],
                    'orders': int(s[1]),
                    'avg_stars': round(s[2], 2),
                    'late_orders': int(s[3]),
                    'late_rate_pct': round(100 * s[3] / s[1], 1) if s[1] else 0.0,
                    'low_rating_1_2_count': int(s[4]),
                }
                for s in ranked_states
            ],
        }
        with st.spinner('Analyzing metrics…'):
            try:
                from gemini import ask
                result = ask('Brazil', prompt, facts)
                if gen:
                    ss[key + 'report'] = result['answer'] + '\n\n' + result['model'] + ' · ' + engine
                else:
                    ss[key + 'chat_q'] = asked
                    ss[key + 'chat'] = result['answer'] + '\n\n' + result['model'] + ' · ' + engine
            except Exception as e:
                detail = str(e) if 'Gemini HTTP' in str(e) or 'missing' in str(e).lower() else type(e).__name__
                st.warning(f'AI analyst unavailable ({detail}). Check the API key or quota and retry.')
    if key + 'chat' in ss:
        q_html = f'<div class="q-label">Q: {html.escape(ss.get(key + "chat_q", ""))}</div>' if ss.get(key + 'chat_q') else ''
        ui.markup(f'<div class="brief response">{q_html}{html.escape(ss[key + "chat"])}</div>')
    if key + 'report' in ss:
        ui.markup('<div class="brief response">' + html.escape(ss[key + 'report']) + '</div>')
        download('Download executive brief', period + '\n' + ss[key + 'report'], 'WhyDrop-brief.txt')

elif page == 'Order evidence':
    st.markdown('#### Regional breakdown')
    state_df = pd.DataFrame(
        [
            {
                'State': s[0],
                'Orders': int(s[1]),
                'Stars': round(s[2], 2),
                'Late': int(s[3]),
                'Late %': round(100 * s[3] / s[1], 1) if s[1] else 0.0,
                'Low ratings (1–2 ★)': int(s[4]),
            }
            for s in states
        ]
    )
    sort_choice = st.selectbox(
        'Rank states by',
        ['Most late orders', 'Highest late rate (%)', 'Most orders', 'Lowest stars'],
        index=0,
    )
    sort_map = {
        'Most late orders': (['Late', 'Orders'], [False, False]),
        'Highest late rate (%)': (['Late %', 'Late'], [False, False]),
        'Most orders': (['Orders', 'State'], [False, True]),
        'Lowest stars': (['Stars', 'Orders'], [True, False]),
    }
    cols_sort, asc_sort = sort_map[sort_choice]
    state_df = state_df.sort_values(by=cols_sort, ascending=asc_sort).reset_index(drop=True)
    st.dataframe(
        state_df,
        hide_index=True,
        width='stretch',
        column_config={
            'Stars': st.column_config.NumberColumn(format='%.2f'),
            'Late %': st.column_config.NumberColumn(format='%.1f%%'),
        },
    )
    download('Export regional summary', state_df.to_csv(index=False), f'whydrop-states-{selected}.csv')

    st.markdown('#### Lowest-rated orders · sample of up to 100')
    ev_filter = st.selectbox('Filter orders', ['All lowest-rated orders', 'Late orders only', '1–2 stars only'], index=0)
    ev_df = pd.DataFrame(
        [
            {
                'Order ID': r[0],
                'Purchase date': r[1],
                'State': r[2],
                'Order value (BRL)': round(float(r[3]), 2),
                'Late': 'Yes' if int(r[4]) == 1 else 'No',
                'Stars': int(r[5]),
            }
            for r in evidence
        ]
    )
    if ev_filter == 'Late orders only':
        ev_df = ev_df[ev_df['Late'] == 'Yes']
    elif ev_filter == '1–2 stars only':
        ev_df = ev_df[ev_df['Stars'] <= 2]
    st.dataframe(
        ev_df,
        hide_index=True,
        width='stretch',
        column_config={'Order value (BRL)': st.column_config.NumberColumn(format='%.2f')},
    )
    download('Export order evidence', ev_df.to_csv(index=False), f'whydrop-evidence-{selected}.csv')

elif page == 'Data & audit':
    ui.markup(
        f'<div class="audit-grid">'
        f'<div class="audit-card"><span>Verified records</span><strong>{total_orders:,}</strong><small>{len(months)} monthly periods analyzed</small></div>'
        f'<div class="audit-card"><span>Cloud engine</span><strong>{engine}</strong><small>Results refreshed every 15 minutes</small></div>'
        f'<div class="audit-card"><span>AI privacy mode</span><strong>Aggregate only</strong><small>No order IDs or PII leave the warehouse</small></div>'
        f'</div>'
    )
    st.markdown('#### Verification ledger')
    st.write('Every metric shown in WhyDrop is computed live against the connected warehouse. Audit IDs below can be matched directly in Snowflake Query History.')
    ledger_df = pd.DataFrame(
        [
            {
                'Analysis step': job_name,
                'Status': 'Verified',
                'Scope': scope,
                'Rows returned': nrows,
                'Engine': engine,
                'Audit ID': qid if qid else 'Local session',
            }
            for job_name, scope, nrows, qid in audit_log
        ]
    )
    st.dataframe(ledger_df, hide_index=True, width='stretch')
    ui.markup(
        '<div class="brief">'
        '<h3>Data preparation & methodology</h3>'
        '<p><b>Source:</b> Brazilian E-Commerce Public Dataset (Olist, Jan–Aug 2018), restricted to delivered orders with payment and customer review records.</p>'
        '<p><b>Late definition:</b> An order is flagged late when the actual delivery date falls after the estimated delivery date shown at checkout.</p>'
        '<p><b>Simulation note:</b> What-if estimates apply the observed on-time average rating to shifted late orders and assume order volume remains constant.</p>'
        '</div>'
    )
