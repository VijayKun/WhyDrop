import csv,io,json,os,sys,threading,sqlite3,hashlib,re
from pathlib import Path
from datetime import date
from decimal import Decimal
from getpass import getpass
ROOT=Path(__file__).parent
db=None
default=None
preview=False
lock=threading.RLock()
local=False
columns='order_id,purchase_date,state,payment_brl,late,rating'
def validate(raw):
    if len(raw)>12000000:raise ValueError('12 MB maximum')
    try:
        text=raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ValueError('File must be UTF-8 encoded CSV.')
    reader=csv.reader(io.StringIO(text,newline=''),strict=True)
    header=[h.strip().lower() for h in next(reader,[])]
    if header!=columns.split(','):raise ValueError('Expected headers: order_id, purchase_date, state, payment_brl, late, rating.')
    late_map={'0':0,'1':1,'false':0,'true':1,'no':0,'yes':1}
    rows=[];ids=set()
    for i,row in enumerate(reader,2):
        if not row or all(cell.strip()=='' for cell in row):continue
        try:
            k,d,state,amount,l,r=[c.strip() for c in row[:6]]
            state=state.upper()
            d=d[:10]
            if not re.fullmatch('[A-Za-z0-9_-]{1,64}',k) or k in ids or not re.fullmatch('[A-Z]{2}',state):raise ValueError()
            if date.fromisoformat(d).isoformat()!=d or not re.fullmatch(r'[0-9]{1,9}(?:[.][0-9]{1,2})?',amount):raise ValueError()
            l_val=late_map.get(l.lower())
            if l_val is None or r not in '12345' or len(r)!=1:raise ValueError()
            ids.add(k);rows.append([k,d,state,amount,l_val,int(r)])
        except ValueError:raise ValueError(f'Invalid or duplicate order at line {i}. Check the sample format.')
    if len(set(r[1][:7] for r in rows))<2:raise ValueError('Include at least two months.')
    return rows
def upload(raw,demo=False,connection=None):
    if demo:raw=raw.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    rows=validate(raw)
    table=('OLIST_' if demo else 'IMPORT_')+hashlib.sha256(raw).hexdigest()[:12].upper()
    with lock:
        conn=connection if connection is not None else db
        cur=conn.cursor()
        try:
            ddl=' (order_id VARCHAR,purchase_date VARCHAR,state VARCHAR,payment_brl DECIMAL(14,2),late INT,rating INT)'
            if local and connection is None:
                cur.execute('CREATE TABLE IF NOT EXISTS '+table+ddl)
                if not cur.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]:
                    cur.executemany('INSERT INTO '+table+' VALUES (?,?,?,?,?,?)',rows)
                    conn.commit()
            else:
                cur.execute(('CREATE TRANSIENT TABLE IF NOT EXISTS ' if demo else 'CREATE TEMPORARY TABLE IF NOT EXISTS ')+table+ddl)
                count=cur.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]
                if count==0:
                    cur.execute('BEGIN')
                    try:
                        for i in range(0,len(rows),6500):
                            cur.execute('INSERT INTO '+table+' SELECT value[0]::VARCHAR,value[1]::VARCHAR,value[2]::VARCHAR,value[3]::NUMBER(14,2),value[4]::INT,value[5]::INT FROM TABLE(FLATTEN(INPUT=>PARSE_JSON(?)))',(json.dumps(rows[i:i+6500]),))
                        cur.execute('COMMIT')
                    except Exception:
                        cur.execute('ROLLBACK')
                        raise
            check=cur.execute('SELECT COUNT(*), COUNT(DISTINCT order_id) FROM '+table).fetchone()
            if tuple(check)!=(len(rows),len(rows)):raise RuntimeError('Row count mismatch')
            print('Verified',table,check,flush=True)
            return table
        finally:
            cur.close()
def start():
    global db,local,default
    os.chdir(ROOT)
    local='--offline' in sys.argv
    if local:db=sqlite3.connect(':memory:',check_same_thread=False)
    else:
        import snowflake.connector
        cfg=ROOT/'account.local.json'
        if cfg.exists():
            opts=json.loads(cfg.read_text('utf-8-sig'))
            print('WhyDrop | Olist |',opts['account'],'|',opts['user'])
            if input('Enter for password, S for browser SSO: ').lower()=='s':opts['authenticator']='externalbrowser'
            else:
                opts['password']=getpass('Snowflake password (hidden): ')
                otp=getpass('MFA code if required, otherwise Enter: ')
                if otp:opts['passcode']=otp
                del otp
            db=snowflake.connector.connect(**opts,paramstyle='qmark',login_timeout=100)
            opts.clear()
        else:db=snowflake.connector.connect(connection_name='whydrop',paramstyle='qmark')
        cur=db.cursor()
        cur.execute('CREATE DATABASE IF NOT EXISTS WHYDROP_OLIST')
        cur.execute('USE SCHEMA WHYDROP_OLIST.PUBLIC')
    default=upload((ROOT/'olist.csv').read_bytes(),True)
    from streamlit.web import cli
    sys.argv=['streamlit','run','studio.py','--server.address=127.0.0.1','--server.port='+('8512' if local else '8511'),'--server.headless=true','--browser.gatherUsageStats=false','--server.fileWatcherType=none']
    cli.main()


def service():
    import base64
    import snowflake.connector
    cfg=json.loads(os.environ['WHYDROP_SNOWFLAKE'])
    cfg['private_key']=base64.b64decode(cfg['private_key'])
    return snowflake.connector.connect(**cfg,paramstyle='qmark',login_timeout=20,network_timeout=30,session_parameters={'QUERY_TAG':'WHYDROP_JUDGES','STATEMENT_TIMEOUT_IN_SECONDS':30})

import time
_hits={}
def allowed(action,limit):
    with lock:
        now=time.monotonic()
        hits=[x for x in _hits.get(action,[]) if now-x<60]
        if len(hits)>=limit:return False
        _hits[action]=hits+[now]
        return True

