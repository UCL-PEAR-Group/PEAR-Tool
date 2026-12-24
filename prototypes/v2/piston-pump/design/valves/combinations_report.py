"""Study 25. Plot the illustrative command map and export its bounds. Requires Node and Matplotlib."""
from pathlib import Path
import argparse
import csv
import json
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def generate(folder):
    folder.mkdir(exist_ok=True, parents=True)
    source = """
    const C=require('./combinations25'),E=require('./envelope24');
    const trial=E.example(),config=C.setup(trial);
    console.log(JSON.stringify([76,80,84,87].map(D=>{
      const m=C.model(config,D);
      return {D,rows:C.rates.map(h=>C.band(m,h)),summary:C.query(m,7,40)};
    })));
    """
    results = json.loads(subprocess.check_output(['node','-e',source],cwd=Path(__file__).parent))
    with (folder/'PEAR_Combinations_25.csv').open('w',newline='',encoding='utf-8') as stream:
        w=csv.writer(stream)
        w.writerow(['Study 14 example only','Ideal delivery','All three modes and splits',
                    'Drive dynamics, resolution, pressure and waveforms unverified'])
        w.writerow(['Actual ID mm','bpm','First flow L/min','Last flow L/min','Count','Upper bound L/min','Upper cause'])
        for trial in results:
            for r in trial['rows']:
                w.writerow([trial['D'],r['h'],r['min'],r['max'],r['count'],r['hi'],r['upper']])
    navy,teal,amber,grey='#11344b','#006d67','#a84816','#476477'
    plt.rcParams.update({'font.size':9,'text.color':navy,'axes.labelcolor':navy,
                         'xtick.color':grey,'ytick.color':grey,'font.family':'DejaVu Sans'})
    fig,(left,right)=plt.subplots(1,2,figsize=(7.35,2.84),gridspec_kw={'width_ratios':[1.2,1]})
    fig.subplots_adjust(left=.068,right=.975,top=.845,bottom=.205,wspace=.235)
    for ax in (left,right):
        ax.set_xlabel('Heart rate (bpm)')
        ax.tick_params(length=0,pad=4)
        ax.spines[:].set_visible(False)
        ax.grid(True,linewidth=.65,color='#c8dce2',alpha=.65)
        ax.set_axisbelow(True)
    main=results[1]
    h=np.arange(40,181)
    q=np.array([r['max'] for r in main['rows']])
    left.set_title('80 mm ID   /   All settings',loc='left',weight='bold',fontsize=9.8,pad=10)
    left.set(xlim=(40,180),ylim=(2,7.12),ylabel='Mean flow (L/min)',xticks=[40,60,80,100,120,140,160,180],yticks=range(2,8))
    left.fill_between(h,2,q,step='mid',color='#d9efe9',zorder=-3)
    left.fill_between(h,q,7,step='mid',color='#f6d9bf',zorder=-2)
    left.step(h,q,where='mid',lw=1.7,color=teal)
    left.scatter([70],[5],c=navy,s=20,zorder=3)
    left.annotate('5 L/min at 70 bpm',(70,5),xytext=(6,4),textcoords='offset points',color=navy)
    left.text(111,3.30,f"{main['summary']['total']:,} of {len(h)*51:,} pairs",ha='center',weight='bold',color=teal)
    left.text(111,2.73,'within the example limits',ha='center',color=teal)
    right.set_title('Upper limit   /   Low rates',loc='left',weight='bold',fontsize=9.8,pad=10)
    right.set(xlim=(39.9,56),ylim=(5.18,7.14),xticks=[40,44,48,52,56],yticks=[5.5,6,6.5,7])
    for trial,colour in zip(results,[navy,teal,amber,'#735b8c']):
        values=np.array([r['max'] for r in trial['rows']])
        first=trial['summary']['full']['first']
        end=first-40
        right.step(h[:end+1],values[:end+1],where='mid',lw=1.8,color=colour)
        right.scatter([first],[7],s=24,color=colour,clip_on=False,zorder=4,label=str(trial["D"])+" mm")
    right.legend(loc='lower right',framealpha=1,edgecolor='none',fontsize=8.2,handlelength=.8,
                 borderaxespad=.0,borderpad=.28,handletextpad=.42,labelspacing=.49)
    right.hlines(7,40,56,color='#735b8c',ls=':',linewidth=1.4)
    right.set_ylabel('L/min',labelpad=0)
    fig.savefig(folder/'PEAR_Combinations_25.png',dpi=250)
    plt.close(fig)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
