import base64
import html
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
import warehouse as w

st.set_page_config(
    page_title='WhyDrop · Delivery Intelligence',
    page_icon=str(Path(__file__).with_name('favicon.svg')),
    layout='wide',
    initial_sidebar_state='auto',
)
import design as ui

ui.styles()
ss = st.session_state
hosted = getattr(w, 'preview', False)
if not hosted and (w.default is None or w.db is None):
    with w.lock:
        if w.default is None or w.db is None:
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
    payload = base64.b64encode(content if isinstance(content, bytes) else content.encode('utf-8')).decode()
    st.markdown(
        f'<a download="{html.escape(filename, quote=True)}" href="data:application/octet-stream;base64,{payload}">{html.escape(label)}</a>',
        unsafe_allow_html=True,
    )


def sidebar_footer():
    st.divider()
    st.markdown('**CodeBros**')
    st.markdown('[Olist Dataset ↗](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [GitHub ↗](https://github.com/VijayKun/WhyDrop)')


with st.sidebar:
    ui.logo()
    page = ui.nav()
    ui.markup(f'<div class="sourcebox"><i></i>{origin}<small>Connected to {engine}</small></div>')
    if not demo and st.button('Restore Olist dataset', icon=':material/restart_alt:', width='stretch'):
        ss.table = w.default
        ss.page = 'Overview'
        st.rerun()
    sidebar_footer()


ui.mobile_header(engine, page, demo=demo)

if page == 'Upload your data':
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
        tab_file, tab_paste = st.tabs(['Upload CSV file', 'Paste CSV text'])
        paste_text = ''
        with tab_file:
            try:
                picker = st.components.v2.component(
                    'csvpicker',
                    html=(
                        '<label class="wd-drop">'
                        '<input type="file" accept=".csv,text/csv" aria-label="Choose CSV file">'
                        '<span class="wd-hint">Max 3 MB · UTF-8 CSV</span>'
                        '<div class="wd-status" role="status"></div>'
                        '</label>'
                    ),
                    css="""
                    .wd-drop{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;background:#f1fbf9;border:2px dashed #5fb3a8;border-radius:16px;padding:28px 18px;text-align:center;cursor:pointer;font-family:'Inter',system-ui,sans-serif}
                    .wd-drop input{max-width:100%;color:#163d44;font-size:13.5px}
                    .wd-drop input::file-selector-button{background:linear-gradient(125deg,#07776e,#0b9085);color:#fff;padding:10px 18px;border:0;border-radius:10px;cursor:pointer;margin-right:12px;font-weight:600;font-size:13.5px}
                    .wd-drop input::file-selector-button:hover{filter:brightness(1.06)}
                    .wd-hint{font-size:12px;color:#52657c}
                    .wd-status{font-size:12.5px;color:#a83236;font-weight:600;min-height:16px}
                    """,
                    js="""
                    export default function({parentElement,setStateValue}){
                      const el=parentElement.querySelector('input');
                      const msg=parentElement.querySelector('.wd-status');
                      el.onchange=async()=>{
                        const f=el.files&&el.files[0];
                        if(!f){return;}
                        if(f.size>3000000||!f.name.toLowerCase().endsWith('.csv')){
                          msg.style.color='#a83236';
                          msg.textContent='Please select a .csv file up to 3 MB.';
                          setStateValue('name','');
                          setStateValue('csv','');
                          return;
                        }
                        msg.style.color='#076453';
                        msg.textContent='Selected: '+f.name;
                        setStateValue('name',f.name);
                        setStateValue('csv',await f.text());
                      };
                    }
                    """,
                )
                chosen = picker(key='whydrop_csvpicker', on_csv_change=lambda: None, on_name_change=lambda: None)
                picked_csv = getattr(chosen, 'csv', None) or ''
                picked_name = getattr(chosen, 'name', None) or ''
                if picked_csv:
                    ss['uploaded_csv_raw'] = picked_csv.encode('utf-8')
                    ss['uploaded_csv_name'] = picked_name or 'Uploaded CSV'
            except Exception:
                file = st.file_uploader(
                    'Drag and drop your orders CSV here',
                    type=['csv'],
                    accept_multiple_files=False,
                    label_visibility='collapsed',
                    key='whydrop_csv_uploader',
                )
                if file is not None:
                    ss['uploaded_csv_raw'] = file.getvalue()
                    ss['uploaded_csv_name'] = file.name
        with tab_paste:
            paste_text = st.text_area(
                'Paste CSV rows (including header)',
                height=165,
                placeholder='order_id,purchase_date,state,payment_brl,late,rating\nA1,2025-01-03,SP,120.00,0,5\nB1,2025-02-11,RJ,150.00,1,2',
                key='whydrop_csv_paste',
            )
            if paste_text.strip():
                ss['uploaded_csv_raw'] = paste_text.strip().encode('utf-8')
                ss['uploaded_csv_name'] = 'Pasted CSV'
        raw = paste_text.strip().encode('utf-8') if paste_text.strip() else ss.get('uploaded_csv_raw', b'')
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
            fname = html.escape(ss.get('uploaded_csv_name', 'Uploaded file'))
            ui.markup(f'<div class="upload-ok">✓ {fname}: verified {len(valid_rows):,} unique orders across {month_count} months — ready to analyze!</div>')
        elif not validation_error:
            st.caption('Upload a CSV file (or paste CSV text), then click **Submit & analyze data**.')
        submit_btn = st.button(
            'Submit & analyze data',
            icon=':material/analytics:',
            type='primary',
            width='stretch',
        )
        if submit_btn:
            if validation_error:
                st.error(f'Fix the CSV before submitting: {validation_error}')
            elif valid_rows is None:
                st.warning('No CSV file detected yet. Choose a file in Upload CSV file, use Paste CSV text — or click "Try instantly with sample dataset" below.')
            else:
                try:
                    if hosted and not w.allowed('imports', 12):
                        raise ValueError('Import limit reached. Retry in one minute.')
                    with st.spinner('Building your analytics workspace…'):
                        ss.table = w.upload(raw, connection=ss.get('live_db'))
                except Exception as e:
                    st.error(str(e) if isinstance(e, ValueError) else f'Could not load the file ({type(e).__name__}). Check the connection and retry.')
                else:
                    ss.pop('uploaded_csv_raw', None)
                    ss.pop('uploaded_csv_name', None)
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
    ui.mobile_bottom_nav(demo=demo)
    st.stop()


t = ss.table
audit_log = []


def rawquery(sql, params, mode, _connection, scope):
    with w.lock:
        cur = _connection.cursor()
        try:
            cur.execute(sql, params)
            return cur.fetchall(), getattr(cur, 'sfqid', None)
        finally:
            cur.close()


query = st.cache_data(ttl=900, show_spinner=False)(rawquery)


def run(job_name, sql, params=()):
    try:
        conn = ss.live_db if hosted else w.db
        rows, qid = query(sql, params, engine, conn, t)
    except Exception:
        if not hosted:
            raise
        st.error('Analysis temporarily unavailable. Reconnect to retry.')
        if st.button('Reconnect to warehouse'):
            old_conn = ss.pop('live_db', None)
            if old_conn is not None:
                try:
                    old_conn.close()
                except Exception:
                    pass
            ss.table = w.default
            st.rerun()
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
if not options:
    st.error('Dataset must include at least two calendar months.')
    st.stop()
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

states = (
    clean(
        run(
            'Regional performance breakdown',
            f"""SELECT state, COUNT(*), AVG(rating*1.0), SUM(late),
 SUM(CASE WHEN rating<=2 THEN 1 ELSE 0 END)
 FROM {t} WHERE {month_expr}=? GROUP BY state ORDER BY 2 DESC,1""",
            (selected,),
        )
    )
    if page in ('Order evidence', 'AI analyst', 'Data & audit')
    else []
)
evidence = (
    run(
        'Order-level evidence sample',
        f"""SELECT order_id,purchase_date,state,payment_brl,late,rating FROM {t}
 WHERE {month_expr}=? ORDER BY rating, late DESC, order_id LIMIT 100""",
        (selected,),
    )
    if page in ('Order evidence', 'Data & audit')
    else []
)

direction = 'fell' if gap < 0 else 'rose'
headline = f'Ratings {direction} {abs(gap):.2f} stars' if round(gap, 2) != 0 else 'Ratings held steady'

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
    ui.metrics(months, i, rate)
    left, right = st.columns([1.85, 1])
    with left, st.container(key='trend'):
        ui.markup('<div class="charttitle">Customer rating trend</div><div class="muted">Monthly average stars · ' + label(months[0][0]) + ' – ' + label(months[-1][0]) + '</div>')
        df = pd.DataFrame({'Month': [label(r[0]) for r in months], 'Stars': [r[2] for r in months], 'Late %': [rate(r) for r in months]})
        span = float(df.Stars.max() - df.Stars.min())
        pad = max(0.16, 0.14 * span)
        low = max(1.0, float(df.Stars.min()) - pad)
        high = min(5.0, float(df.Stars.max()) + pad)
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
    st.caption(
        f'{total_orders:,} verified orders in this workspace · pp = percentage points · '
        + ('Each order uses its latest review and compares actual vs. estimated delivery date.' if demo else 'Each uploaded row represents one rated order.')
    )

elif page == 'What-if lab':
    st.write('Estimate how your average customer rating could improve if a share of late orders were delivered on time.')
    if None in (b[4], b[5]) or b[1] == 0:
        st.warning('This month needs both late and on-time orders to run a simulation. Select a different reporting month.')
    else:
        @st.fragment
        def render_whatif():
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
                    st.rerun(scope='fragment')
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
            base = alt.Chart(cmp_df).encode(
                y=alt.Y('Scenario:N', title=None, sort=None),
                x=alt.X('Stars:Q', scale=alt.Scale(domain=[0, 5.3]), title='Average rating (out of 5)', axis=alt.Axis(values=[0, 1, 2, 3, 4, 5], format='.0f')),
                tooltip=['Scenario', alt.Tooltip('Stars:Q', format='.2f')],
            )
            bars = base.mark_bar(cornerRadiusEnd=6, height=30).encode(
                color=alt.Color('Color:N', scale=None, legend=None),
            )
            bar_labels = base.mark_text(align='left', dx=6, fontWeight='bold', color='#16273b').encode(
                text=alt.Text('Stars:Q', format='.2f'),
            )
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

        render_whatif()

elif page == 'AI analyst':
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

    key = t + selected
    q_key = f'ai_question_{t}_{selected}'
    hist_key = key + 'history'
    if q_key not in ss:
        ss[q_key] = ''
    if hist_key not in ss:
        ss[hist_key] = []

    def pick_prompt(prompt_text):
        ss[q_key] = prompt_text

    def clear_prompt():
        ss[q_key] = ''

    report_data = ss.get(key + 'report_data')
    history = ss.get(hist_key, [])
    has_output = bool(report_data or history)
    consent = demo or ss.get('consent' + t, False)
    gen = False
    chat = False
    mode_key = f'ai_mode_{t}_{selected}'
    if mode_key not in ss:
        ss[mode_key] = 'Instant'

    with st.container(key='ai_stage'):
        stage_sub = (
            f'{label(selected)} · {int(b[1]):,} orders · {rate(b):.1f}% late · {gap:+.2f} ★ vs {label(a[0])}'
        )
        ui.ai_stage_heading(
            'Ready when you are.' if not has_output else f'AI Analyst · {label(selected)}',
            stage_sub,
            compact=has_output,
        )

        # Render existing brief & conversation thread cleanly above the composer bar
        if report_data:
            ui.ai_brief_card(report_data['period'], report_data['answer'], report_data['model'], report_data['engine'])
            download(
                'Download executive brief',
                f"{report_data['period']}\n\n{report_data['answer']}\n\n{report_data['model']} · {report_data['engine']}\n",
                'WhyDrop-brief.txt',
            )

        if history:
            for item in history:
                ui.ai_message(item)
            act_l, act_r = st.columns([2, 1], vertical_alignment='center')
            with act_l:
                transcript = '\n\n'.join(
                    f"Q ({item['time']} · {item['mode']}): {item['q']}\nA ({item['model']} · {item['engine']}): {item['a']}"
                    for item in history
                )
                download('Export conversation', f'WhyDrop AI Transcript · {period}\n\n{transcript}\n', 'whydrop-ai-chat.txt')
            with act_r:
                if st.button('Clear chat', key=f'clear_chat_{t}_{selected}', width='stretch'):
                    ss[hist_key] = []
                    st.rerun()

        # Centered ChatGPT-style floating pill composer bar
        with st.container(key='ai_composer'):
            c_plus, c_input, c_mode, c_send = st.columns([0.55, 5.2, 1.55, 0.6], vertical_alignment='center', gap='small')
            with c_plus:
                with st.popover('+', help='Quick actions'):
                    gen = st.button(
                        'Generate executive brief',
                        icon=':material/auto_awesome:',
                        width='stretch',
                        disabled=not consent,
                        key=f'pop_brief_{t}_{selected}',
                    )
                    st.button(
                        'Clear prompt',
                        icon=':material/backspace:',
                        width='stretch',
                        disabled=not ss.get(q_key, ''),
                        on_click=clear_prompt,
                        key=f'pop_clear_{t}_{selected}',
                    )
                    if st.button('Order evidence', icon=':material/receipt_long:', width='stretch', key=f'pop_ev_{t}_{selected}'):
                        ss.page = 'Order evidence'
                        st.rerun()
                    if st.button('What-if lab', icon=':material/tune:', width='stretch', key=f'pop_wi_{t}_{selected}'):
                        ss.page = 'What-if lab'
                        st.rerun()
            with c_input:
                question = st.text_input(
                    'Ask WhyDrop',
                    placeholder=f'Ask WhyDrop about {label(selected)}…',
                    max_chars=500,
                    label_visibility='collapsed',
                    key=q_key,
                )
            with c_mode:
                mode = st.selectbox(
                    'Response mode',
                    ['Instant', 'Deep dive', 'Action plan'],
                    label_visibility='collapsed',
                    key=mode_key,
                )
            with c_send:
                chat = st.button(
                    '',
                    icon=':material/arrow_upward:',
                    type='primary',
                    help='Send question',
                    disabled=not (question.strip() and consent),
                    key=f'send_{t}_{selected}',
                )

        if not demo:
            consent = st.checkbox(
                'Send this imported dataset’s aggregate summaries to Google for this request.',
                key='consent' + t,
            )

        mode_guidance = {
            'Instant': 'Keep the answer crisp and executive-ready.',
            'Deep dive': 'Compare months and top late states quantitatively using exact provided figures.',
            'Action plan': 'Prioritize concrete, measurable operational steps tied to the top late states.',
        }[mode]

        # Suggested prompt chips under the pill bar
        quick = [
            f'Top state to investigate in {label(selected)}?',
            f'Compare late vs on-time ratings in {label(selected)}.',
            f'What changed from {label(a[0])} to {label(selected)}?',
            'One measurable action to test next.',
        ]
        quick_full = [
            f'Which state should we investigate first in {label(selected)}, and why?',
            f'Compare late and on-time ratings in {label(selected)}.',
            f'What changed most between {label(a[0])} and {label(selected)}?',
            'Give one measurable action to test next.',
        ]
        with st.container(key='ai_chips'):
            ch1 = st.columns(2, gap='small')
            ch2 = st.columns(2, gap='small')
            for idx, (col, chip_label, qp) in enumerate(zip(ch1 + ch2, quick, quick_full)):
                is_loaded = ss.get(q_key, '').strip() == qp
                col.button(
                    ('✓ ' if is_loaded else '') + chip_label,
                    key=f'qp_{idx}_{t}_{selected}',
                    width='stretch',
                    disabled=not consent,
                    on_click=pick_prompt,
                    args=(qp,),
                )

        ui.ai_composer_note(engine, int(b[1]), len(states))

        ai_limited = hosted and (gen or chat) and not w.allowed('ai', 15)
        if ai_limited:
            st.warning('AI usage limit reached. Try again in one minute.')
        if (gen or chat) and not ai_limited:
            asked = question.strip()
            prompt = (
                'Write a short executive investigation using exactly these labeled lines: '
                'Findings: ..., Possible explanation: ..., Limitations: ..., One measurable next step: ... '
                f'Compare the two selected months and quantify the late and on-time rating gap. {mode_guidance} Use under 140 words.'
                if gen
                else f'{asked}\nStyle: {mode_guidance}'
            )
            cache_store = ss.setdefault('ai_response_cache', {})
            cache_key = (t, selected, mode, bool(gen), ' '.join(asked.lower().split()))
            with st.spinner('Thinking…'):
                try:
                    if cache_key in cache_store:
                        result = cache_store[cache_key]
                    else:
                        from gemini import ask
                        result = ask('Brazil', prompt, facts)
                        cache_store[cache_key] = result
                    if gen:
                        ss[key + 'report_data'] = {
                            'answer': result['answer'],
                            'model': result['model'],
                            'engine': engine,
                            'period': period,
                        }
                    else:
                        ss[hist_key].append(
                            {
                                'q': asked,
                                'a': result['answer'],
                                'model': result['model'],
                                'engine': engine,
                                'mode': mode,
                                'time': datetime.now().strftime('%H:%M'),
                            }
                        )
                    st.rerun()
                except Exception as e:
                    detail = str(e) if 'Gemini HTTP' in str(e) or 'missing' in str(e).lower() else type(e).__name__
                    st.warning(f'AI analyst unavailable ({detail}). Check the API key or quota and retry.')

        top_state = ranked_states[0] if ranked_states else None
        with st.expander(f'Live context & JSON sent to Gemini ({int(b[1]):,} orders · {len(states)} states)'):
            ui.ai_context_card(label(selected), b, a, top_state, engine)
            st.json(facts, expanded=False)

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
    if not state_df.empty:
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
    ev_where = ''
    ev_job = 'Order-level evidence sample'
    if ev_filter == 'Late orders only':
        ev_where = ' AND late=1'
        ev_job = 'Late order evidence sample'
    elif ev_filter == '1–2 stars only':
        ev_where = ' AND rating<=2'
        ev_job = 'Low-rating evidence sample'
    filtered_evidence = (
        run(
            ev_job,
            f"""SELECT order_id,purchase_date,state,payment_brl,late,rating FROM {t}
 WHERE {month_expr}=?{ev_where} ORDER BY rating, late DESC, order_id LIMIT 100""",
            (selected,),
        )
        if ev_where
        else evidence
    )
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
            for r in filtered_evidence
        ]
    )
    st.dataframe(
        ev_df,
        hide_index=True,
        width='stretch',
        column_config={'Order value (BRL)': st.column_config.NumberColumn(format='%.2f')},
    )
    download('Export order evidence', ev_df.to_csv(index=False), f'whydrop-evidence-{selected}.csv')

elif page == 'Data & audit':
    is_snowflake = engine == 'Snowflake'
    cache_note = 'Results refreshed every 15 minutes' if is_snowflake and demo else 'Computed live for this session'
    source_note = (
        'Brazilian E-Commerce Public Dataset (Olist, Jan–Aug 2018), restricted to delivered orders with payment and customer review records.'
        if demo
        else 'User-imported CSV dataset isolated to this session, validated for required headers, dates, unique order IDs, amounts, delay flags, and ratings.'
    )
    audit_note = (
        'Every metric shown in WhyDrop is computed live against the connected warehouse. Audit IDs below can be matched directly in Snowflake Query History.'
        if is_snowflake
        else 'Every metric shown in WhyDrop is computed live against the connected local SQLite session.'
    )
    ui.markup(
        f'<div class="audit-grid">'
        f'<div class="audit-card"><span>Verified records</span><strong>{total_orders:,}</strong><small>{len(months)} monthly periods analyzed</small></div>'
        f'<div class="audit-card"><span>Query engine</span><strong>{engine}</strong><small>{cache_note}</small></div>'
        f'<div class="audit-card"><span>AI privacy mode</span><strong>Aggregate only</strong><small>No order IDs or PII leave the warehouse</small></div>'
        f'</div>'
    )
    st.markdown('#### Verification ledger')
    st.write(audit_note)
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
        f'<p><b>Source:</b> {source_note}</p>'
        '<p><b>Late definition:</b> An order is flagged late when the actual delivery date falls after the estimated delivery date shown at checkout.</p>'
        '<p><b>Simulation note:</b> What-if estimates apply the observed on-time average rating to shifted late orders and assume order volume remains constant.</p>'
        '</div>'
    )

ui.mobile_bottom_nav(demo=demo)
