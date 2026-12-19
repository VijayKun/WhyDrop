import csv,zipfile,io,sys
from collections import defaultdict
from pathlib import Path

def prepare(src,dest):
    with zipfile.ZipFile(src) as z:
        def records(name):
            with z.open('olist_'+name+'_dataset.csv') as f:
                yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf8'))
        states={r['customer_id']:r['customer_state'] for r in records('customers')}
        scores={}
        for r in records('order_reviews'):
            k=r['order_id']
            if r['review_score']:
                scores[k]=max(scores.get(k,('','')),(r['review_answer_timestamp'],r['review_score']))
        payments=defaultdict(int)
        for r in records('order_payments'):
            payments[r['order_id']]+=round(float(r['payment_value'])*100)
        with open(dest,'w',newline='',encoding='utf8') as out:
            w=csv.writer(out)
            w.writerow(['order_id','purchase_date','state','payment_brl','late','rating'])
            for r in records('orders'):
                d=r['order_purchase_timestamp'][:10]
                k=r['order_id']
                delivered=r['order_delivered_customer_date'][:10]
                estimated=r['order_estimated_delivery_date'][:10]
                if '2018-01-01'<=d<'2018-09-01' and r['order_status']=='delivered' and delivered and estimated and k in scores and k in payments:
                    w.writerow([k,d,states[r['customer_id']],f'{payments[k]/100:.2f}',int(delivered>estimated),scores[k][1]])
if __name__=='__main__':prepare(sys.argv[1],Path(__file__).with_name('olist.csv'))
