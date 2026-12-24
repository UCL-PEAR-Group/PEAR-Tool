"""Recreate the Study 24 figure and data with Node and Matplotlib. Pass an output directory."""
from pathlib import Path
import argparse
import csv
import json
import subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def make(output):
    output.mkdir(exist_ok=True, parents=True)
    script = """
    const E=require('./envelope24'), x=E.example(), z=E.prepare(x), r=E.solve(x);
    const rows=Array.from({length:601},(_,i)=>E.evaluate(z,72+i/20));
    console.log(JSON.stringify({rows,r,x}));
    """
    src = subprocess.check_output(["node","-e",script], cwd=Path(__file__).parent)
    data = json.loads(src)
    x, r, rows = data['x'], data['r'], data['rows']
    lo, hi = (r['joint'][k] for k in ('lo','hi'))
    D = [o['D'] for o in rows]
    stroke = [o['max'] for o in rows]
    limit = r['limits']['stroke']
    cap = [100*(x['bounds'][0]/o['peaks'][0]-1) for o in rows]
    rear = [100*(x['bounds'][2]/o['peaks'][2]-1) for o in rows]
    travel = [100*(limit/s-1) for s in stroke]
    best = r['optimum']
    with (output/'envelope24.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['Actual ID mm','Longest sweep mm','Travel reserve %','Cap pulse reserve %','Rod pulse reserve %'])
        w.writerows(zip(D,stroke,travel,cap,rear))
    navy, teal, amber, muted = '#102f45','#00786e','#ac5220','#476477'
    plt.rcParams.update({'font.size':9.5,'text.color':navy,'axes.labelcolor':navy,
                         'xtick.color':muted,'ytick.color':muted,'font.family':'DejaVu Sans'})
    for kind in ['stroke','reserve']:
        fig, ax=plt.subplots(figsize=(7.35,2.66))
        fig.subplots_adjust(left=.10,right=.973,top=.95,bottom=.23)
        ax.set_axisbelow(True)
        ax.grid(axis='y',color='#dce5eb',linewidth=.7)
        for edge in ('top','left','right'):
            ax.spines[edge].set_visible(False)
        ax.spines['bottom'].set_color('#9bb1bd')
        ax.tick_params(length=0,pad=5)
        ax.set_xlabel('Working cylinder ID (mm)',labelpad=5)
        ax.axvspan(lo,hi,color='#def2eb',lw=0,zorder=-3)
        if kind=='stroke':
            ax.set(xlim=(72,102),ylim=(19,46),xticks=range(72,103,5),yticks=range(20,46,5),
                   ylabel='One-way travel (mm)')
            ax.plot(D,stroke,color=navy,lw=2.2)
            ax.axhline(limit,color=amber,ls='--',lw=1.3)
            ax.text(72.3,30.9,'29.655 mm available',color=amber,fontsize=9)
            ax.text(72.3,22.3,'Travel exceeds allowance',color=muted,fontsize=9)
            ax.text((lo+hi)/2,42.2,'Shared interval',color=teal,ha='center',weight='bold')
            ax.text((lo+hi)/2,39.2,f'{lo:.2f}–{hi:.2f} mm',color=teal,ha='center')
            ax.text(99.4,40.7,'Rod port\nlimit',color=muted,ha='center',va='center')
            for d in (76,90):
                y=stroke[D.index(d)]
                ax.scatter(d,y,s=33,color=teal,zorder=4)
                ax.annotate(f'{d} mm ID  ·  {y:.2f} mm',(d,y),xytext=(6,6) if d==76 else (-39,-23),
                            textcoords='offset points',fontsize=9,color=navy)
        else:
            ax.set(xlim=(74,102),ylim=(-.065,.242),xticks=range(74,103,4),
                   yticks=[-.05,0,.05,.10,.15,.20],ylabel='Flow headroom (%)')
            ax.axhline(0,color='#748999',lw=.9)
            ax.plot(D,cap,color=navy,lw=1.65)
            ax.plot(D,rear,color=teal,lw=1.85)
            ax.text(76,.067,'Cap port',color=navy,fontsize=9)
            ax.text(74.6,.164,'Rod port',color=teal,fontsize=9)
            d=best['lo']
            y=100*(best['factor']-1)
            ax.scatter(d,y,s=42,color=amber,zorder=4)
            ax.annotate(f'Shared limit  +{y:.3f}%\nat {d:.2f} mm ID',(d,y),xytext=(-50,39),
                textcoords='offset points',fontsize=9,color=amber,weight='bold',bbox=dict(facecolor='white',edgecolor='none',pad=1.6),
                arrowprops=dict(arrowstyle='-',color=amber,lw=.9))
            ax.text(77,-.044,'Insufficient travel',ha='left',color=muted,fontsize=9)
        fig.savefig(output/('envelope24_'+kind+'.png'),dpi=250)
        plt.close(fig)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    make(parser.parse_args().output)
