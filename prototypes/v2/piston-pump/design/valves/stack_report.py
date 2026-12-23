"""Study 18. Reproduce the report figures with Python, Matplotlib and Node."""
import argparse
import json
import subprocess
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE=Path(__file__).resolve().parent
TEAL,BLUE,COPPER,INK='#006f6c','#546b95','#a84921','#14364a'
def axes(ax):
    ax.set_axisbelow(True)
    ax.grid(True,color='#d9e6ec',lw=.55)
    ax.spines[['top','right']].set_visible(False)
    for s in ('bottom','left'):
        ax.spines[s].set_color('#b5c8d1')
    ax.tick_params(length=0,pad=4)


def thermal(folder):
    code="const f=require('./stack18.js');console.log(JSON.stringify([0,20].map(extra=>f.compare({...f.demo,extra}))))"
    series=json.loads(subprocess.check_output(['node','-e',code],cwd=HERE))
    fig=plt.figure(figsize=(520/72,202/72))
    for i,d in enumerate(series):
        ax=fig.add_axes([.106+.466*i,.219,.39,.547])
        x,six,eight,cap=np.array(d['curve']).T
        for y,col,name,dash in [(six,BLUE,'Six ties','-'),(eight,TEAL,'Eight ties','-'),(cap,COPPER,'Trial ceiling','--')]:
            ax.plot(x,y,color=col,lw=1.8,label=name,ls=dash)
            if y[0]<900<y[-1]:
                crossing=float(np.interp(900,y,x))
                ax.scatter(crossing,900,s=18,color=col,zorder=4)
                ax.text(crossing+(-1 if col==BLUE else 1.5),975 if col==BLUE else 759,
                        f'{crossing:.1f} K',color=col,weight='bold',ha='center')
        ax.set(xlim=(0,17),ylim=(0,1500),xticks=[0,4,8,12,17],yticks=[0,300,600,900,1200,1500],
               xlabel='Temperature rise (K)',ylabel='Mean tension per tie (N)' if i==0 else '')
        axes(ax)
        ax.set_title(['Original tie path','Extra 20 µm/kN in tie path'][i],size=9,weight='bold',color=INK,pad=6)
        if i==0: handles,labels=ax.get_legend_handles_labels()
    fig.legend(handles,labels,ncol=3,loc='upper center',frameon=False)
    fig.savefig(folder/'temperature.pdf')
    plt.close(fig)


def offset(folder):
    code="const f=require('./stack18.js');console.log(f.compare(f.demo).layouts[1].rows[1].response.dD)"
    delta=float(subprocess.check_output(['node','-e',code],cwd=HERE))
    theta=np.arange(361)
    r=(76+delta)/2
    e=.015
    h=r-35
    fig=plt.figure(figsize=(520/72,173/72))
    ax=fig.add_axes([.109,.235,.848,.555])
    for dx,c,n,style in [(0,BLUE,'Concentric station','--'),(e,TEAL,'15 µm offset','-')]:
        eps=100*(1-(h-dx*np.cos(np.deg2rad(theta)))/3.53)
        ax.plot(theta,eps,color=c,label=n,ls=style,lw=1.8)
    ax.set(xlim=(0,360),xticks=np.arange(0,361,45),ylim=(14.2,15.4),xlabel='Angle from the offset direction (degrees)',ylabel='Squeeze (%)')
    axes(ax)
    ax.text(180,14.46,'14.39%',ha='center',weight='bold',color=TEAL)
    ax.text(11,15.27,'15.24%',ha='left',weight='bold',color=TEAL)
    fig.legend(ncol=2,loc='upper center',frameon=False)
    fig.savefig(folder/'offset.pdf')
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    folder=p.parse_args().directory
    folder.mkdir(exist_ok=True,parents=True)
    with mpl.rc_context({'font.size':8.4,'text.color':INK,'xtick.color':INK,'ytick.color':INK,
                         'axes.labelcolor':INK,'pdf.fonttype':42}):
        thermal(folder)
        offset(folder)
