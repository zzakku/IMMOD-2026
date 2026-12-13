from engine import run
from pathlib import Path
from statistics import mean, stdev
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = Path(__file__).resolve().parent
rates = [.2,.4,.6,.8,1,1.2,1.4,1.5,1.6,1.8,2,2.5,3,3.5,4]
sizes = [1,2,3,4,5,6]

def save(name, rows):
    with (out/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def plot(name,x,y,series,log=False):
    fig,ax=plt.subplots(figsize=(8.3,4.2),layout='constrained')
    for (label,a,b),marker in zip(series,'os^DvP'):
        ax.plot(a,b,label=label,marker=marker,markevery=max(1,len(a)//16),ms=4,lw=1.6)
    if log: ax.set_yscale('log')
    ax.set(xlabel=x,ylabel=y);ax.grid(alpha=.25);ax.legend(ncol=3,fontsize=10)
    fig.savefig(out/(name+'.png'),dpi=240);plt.close(fig)

if __name__=='__main__':
    raw=[];summary=[];traces=[]
    for n in sizes:
        for rate in rates:
            sample=[]
            for seed in range(42,52):
                tr=[] if rate==2 and seed==42 and n<=3 else None
                sample.append(run(rate,n,seed,trace=tr))
                if tr: traces.append((f'N₃ = {n}',*zip(*tr)))
            raw.extend(sample)
            row=dict(rate=rate,n=n)
            for key in ['throughput','latency','p95','q3','u3','wip','orders','errors']:
                vals=[r[key] for r in sample];row[key]=mean(vals);row[key+'_ci']=2.262*stdev(vals)/10**.5
            summary.append(row)
    save('runs.csv',raw);save('summary.csv',summary)
    for key,title in [('latency','Среднее время заказа, с'),('throughput','Успешный выход, сообщ./с'),('p95','95-й процентиль, с')]:
        plot(key,'Интенсивность входа, сообщ./с',title,[(f'N₃ = {n}',rates,[r[key] for r in summary if r['n']==n]) for n in sizes],key!='throughput')
    plot('queue','Модельное время, с','В очереди C3, сообщ.',traces)
    for row in summary:
        if row['rate'] in (1,1.4,1.6,2,3,4): print(*(round(row[k],3) for k in ('rate','n','latency','latency_ci','p95','throughput','q3','u3')))
    print([r for r in raw if r['rate']==2 and r['seed']==42][:3])
