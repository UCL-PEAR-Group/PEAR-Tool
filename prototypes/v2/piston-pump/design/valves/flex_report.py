"""Study 17 · reproduce the comparison graphics and tables in a folder.

Run python3 valves/flex_report.py plots17 from the design directory.
Requires Python 3, NumPy, Matplotlib and Node. Static comparison only.
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from flex_check import check, section, PORT, pitch_result

INK, TEAL, ORANGE, BLUE = '#14364a','#006f6c','#b24c1b','#546b95'
LINE, FOG = '#d5e1e7','#ecf4f5'
HERE = Path(__file__).resolve().parent


def js_example():
    code = """
const F=require('./flex17.js'), clock=require('./clock.js'), x=F.demo;
const z=F.compare(x);
const ports=[30,210].map(d=>({x:26*Math.cos(d*Math.PI/180),y:26*Math.sin(d*Math.PI/180),d:22,gap:1}));
for(const row of z.rotation)row.margin=clock.at({n:6,pcd:x.pcd,tool:16,cap:ports,rear:ports},row.phi);
console.log(JSON.stringify(z));"""
    return json.loads(subprocess.check_output(['node','-e',code],cwd=HERE))


def fig(height):
    return plt.figure(figsize=(520/72,height/72))


def tidy(ax):
    for s in ('right','top'):
        ax.spines[s].set_visible(False)
    for s in ('bottom','left'):
        ax.spines[s].set_color('#adc5cf')
    ax.tick_params(length=0,pad=5)
    ax.set_axisbelow(True)
    ax.grid(color=LINE,linewidth=.5)


def save(f,path):
    f.savefig(path,format='pdf')
    plt.close(f)


def comparison(folder, rows, js):
    def mean(id,n,mode):
        return max(r[mode] for r in rows if r['n']==n and r['design']==id)
    labels=['Six · 8 mm stock','Six · +2 mm boss','Six · 10 mm stock','Eight · 8 mm stock']
    designs=[('recessed',6),('boss',6),('thick',6),('recessed',8)]
    f=fig(179)
    ax=f.add_axes([.23,.23,.69,.60])
    y=np.arange(4)
    for (m,c,label,dy) in [('pinned_um',TEAL,'Free rotation',-.15),('fixed_um',BLUE,'Restrained rotation',.15)]:
        v=[100*mean(a,n,m)/mean('recessed',6,m) for a,n in designs]
        ax.barh(y+dy,v,.235,color=c,label=label)
        for yy,p in zip(y,v):
            ax.text(p+1.2,yy+dy,f'{p:.1f}%',va='center',color=c,weight='bold')
    ax.set(yticks=y,yticklabels=labels,ylim=(3.45,-.45),xlim=(0,112),xticks=[0,20,40,60,80,100],
           xlabel='Largest pitch mean relative to the six-bolt reference (%)')
    tidy(ax)
    ax.grid(axis='y',visible=False)
    ax.spines['bottom'].set_visible(False)
    f.legend(loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.55,1.01))
    save(f,folder/'comparison.pdf')
    # Compare all 70 mean pairs to the independent implementation.
    for r in rows:
        row=next(a for a in js['rows'] if a['n']==r['n'] and a['key']==r['design'])['rows'][r['pitch']-1]
        for m in ('pinned','fixed'):
            np.testing.assert_allclose(row[m]['mean'],r[m+'_um'],atol=2e-10,rtol=1e-9)


def profiles(folder):
    f=fig(188)
    ax=f.add_axes([.086,.13,.88,.74],aspect='equal')
    def patch(r,z,w,h,c):
        ax.add_patch(Rectangle((r,z),w,h,facecolor=c,edgecolor=INK,linewidth=.65))
    for r,w,h in [(12,3,8),(15,3,5),(34,3,5),(37,3.25,8),(45,7,8)]:
        patch(r,0,w,h,'#d5e7ea')
    patch(40.25,2.64,4.75,5.36,'#d5e7ea')
    for r in (12,37):
        patch(r,8,3,2,'#69bbb1')
    ax.add_patch(Rectangle((40.25,0),4.75,2.64,facecolor='#f9e0bf',edgecolor=ORANGE,linestyle='--',linewidth=.8))
    for r in (18,34):
        ax.plot([r,r],[0,5],color=INK,lw=.9)
    ax.text(26,2.2,'Ø16 through',ha='center',weight='bold')
    ax.annotate('',(15,6.5),(37,6.5),arrowprops=dict(arrowstyle='<->',color=ORANGE,lw=.8))
    ax.text(26,7,'Ø22 recess · 3 deep',ha='center',color=ORANGE)
    ax.annotate('',(12,11),(40,11),arrowprops=dict(arrowstyle='<->',color=TEAL,lw=.8))
    ax.text(26,11.4,'Ø28 integral boss · 2 high',ha='center',color=TEAL,weight='bold')
    ax.text(42.625,1,'Gland',ha='center',va='center',color=ORANGE,weight='bold',size=7.9)
    ax.text(47,9.6,'Dry face',ha='center',weight='bold')
    ax.text(26,-1.15,'Wet face',ha='center',weight='bold')
    ax.set(xlim=(11.8,52.3),ylim=(-1.65,12.7),xticks=[12,15,18,26,34,37,40.25,45,52],
           yticks=[0,2.64,5,8,10],yticklabels=['0','2.64','5','8','10'],ylabel='Height (mm)')
    ax.set_xticklabels(['12','15','18','26','34','37','40.25','45','52'])
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(length=2,pad=2)
    f.text(.52,.025,'Radius from cylinder axis (mm)   /   Section through one valve centre',ha='center',size=8)
    save(f,folder/'section.pdf')


def stiffness(folder):
    theta=np.linspace(0,90,901)
    f=fig(170)
    ax=f.add_axes([.12,.24,.85,.57])
    curves={}
    for key,name,colour,style in [('through','Through only',INK,':'),('recessed','Recessed',ORANGE,'-'),
        ('boss','With boss',TEAL,'-'),('thick','Thicker plate',BLUE,'--')]:
        curves[key]=section(key,np.deg2rad(theta))[1]
        ax.plot(theta,curves[key],label=name,color=colour,ls=style,lw=1.6)
    ax.set(xlim=(0,90),ylim=(600,3500),xticks=[0,15,30,45,60,75,90],
           ylabel='Second moment (mm⁴)',xlabel='Angle on the faceplate (degrees)')
    tidy(ax)
    ax.axvline(30,color=INK,lw=.7)
    ax.text(31.5,3130,'Valve axis',size=7.6)
    f.legend(ncol=4,loc='upper center',frameon=False)
    np.savetxt(folder/'section.csv',np.column_stack([theta,*curves.values()]),delimiter=',',
               header='angle_deg,'+','.join(k+'_mm4' for k in curves),comments='')
    save(f,folder/'stiffness.pdf')


def thickness(folder):
    f=fig(185)
    grid=np.linspace(8,13,51)
    raw=[grid]
    for i,(mode,colour,label) in enumerate([('pinned',TEAL,'Free rotation'),('fixed',BLUE,'Restrained rotation')]):
        ax=f.add_axes([.10+.487*i,.23,.39,.61])
        target=max(pitch_result('recessed',8,j)[mode+'_um'] for j in range(8))
        m=[max(pitch_result('recessed',6,j,stock=t)[mode+'_um'] for j in range(6)) for t in grid]
        raw.extend([np.array(m),np.full_like(grid,target)])
        ax.plot(grid,m,color=colour,lw=1.8)
        ax.axhline(target,color=ORANGE,ls='--',lw=1.4)
        x=np.interp(target,m[::-1],grid[::-1])
        ax.plot(x,target,'o',color=ORANGE,ms=4)
        ax.annotate(f'{x:.1f} mm',(x,target),(-15,24),textcoords='offset points',
                    arrowprops=dict(arrowstyle='-',lw=.8,color=INK),weight='bold',ha='left')
        ax.set(xlim=(8,13),xticks=range(8,14),ylim=(0,max(m)*1.09),
               xlabel='Six-bolt stock (mm)',ylabel='Pitch mean (µm)' if not i else '')
        ax.set_title(label,color=colour,size=9.1,weight='bold',pad=6)
        tidy(ax)
    np.savetxt(folder/'stock.csv',np.column_stack(raw),delimiter=',',comments='',
               header='stock_mm,free6_um,free8_at8_um,fixed6_um,fixed8_at8_um')
    save(f,folder/'stock.pdf')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    folder=p.parse_args().directory
    folder.mkdir(exist_ok=True,parents=True)
    rows=check()
    js=js_example()
    with mpl.rc_context({'font.size':8.4,'text.color':INK,'xtick.color':INK,'ytick.color':INK,
                         'axes.labelcolor':INK,'pdf.fonttype':42}):
        comparison(folder,rows,js)
        profiles(folder)
        stiffness(folder)
        thickness(folder)
    with (folder/'clock.csv').open('w',newline='',encoding='utf-8') as f:
        c=csv.writer(f)
        c.writerow(['first_deg','pinned_um','fixed_um','tool_margin_mm'])
        for r in js['rotation']:
            c.writerow([r['phi'],r['pinned']['mean'],r['fixed']['mean'],r['margin']])
    print('Python and handler agree across all 70 pitches.')
