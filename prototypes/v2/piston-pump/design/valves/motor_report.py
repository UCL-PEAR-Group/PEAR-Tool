"""Regenerate Study 29 figures, calculation data and the LaTeX comparison note."""
from pathlib import Path
import argparse
import json
import subprocess
import shutil
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
CODE = r"""
const M=require('./motor29'),A=require('./actuator28'),B=require('./barrel26'),E=require('./envelope24');
const x={...E.example(),cc:5,cr:6,ic:0,ir:0},p=M.demo;
function moves(kind,D,qh){
 const law=A.profile(kind);
 const events=B.size(x,D,B.read(qh)).events.filter(e=>e.mode==='II');
 return events.map(e=>({...e,...A.demand(law,e,.4),D,rod:8,b:law.b}));
}
const swept=[],discs=[],pairs=['5,70','7,50','2,180'];
for(const D of [76,80,84,87]){
 const rows=moves('screw',D,pairs.join('\n')),z=M.screen('screw',rows,p,1024);
 swept.push({D,I:z.cases.map(c=>c.I),U:z.cases.map(c=>c.U)});
}
for(const line of pairs){
 const rows=moves('disc',80,line),d=M.data('disc',rows[0],p);
 const z=M.screen('disc',rows,p,1024),terms=[];
 for(const back of [true,false]) for(let j=0;j<=4096;j++){
   const a=M.terms(d,j/4096,back);
   terms.push([a.A,a.B]);
 }
 discs.push({line,terms,lo:z.conflict?null:z.lo,hi:z.conflict?null:z.hi,best:z.best,
             I:z.cases.map(c=>c.I),U:z.cases.map(c=>c.U)});
}
console.log(JSON.stringify({swept,discs,p,kt:M.Kts}));
"""


def main(folder, tex):
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    data = json.loads(subprocess.check_output(["node", "-e", CODE], cwd=HERE))
    # Closed-form direct drive result for the three named duties, independent
    # of the handler. The pressure and moving acceleration signs align on advance.
    def peak_current(d, kt):
        ac = math.pi*d**2/4
        ar = ac-math.pi*8**2/4
        arm = .012/(2*math.pi)
        accel = 10/math.sqrt(3)*1e3*(2*180)/(((ac+ar)/2)*24**2)
        torque = arm*((13*ac-ar)/1000+8+.5*accel)+.003+26.68e-6*accel/arm
        return torque/kt
    for row in data["swept"]:
        for i, kt in enumerate(data["kt"]):
            assert abs(row["I"][i]-peak_current(row["D"],kt))<1e-8
    d = np.linspace(74,88,281)
    low = math.sqrt(32/(1-32.8125/33))
    ceilings = []
    for kt in data["kt"]:
        l,h = 74,88
        for _ in range(50):
            m=(l+h)/2
            if peak_current(m,kt)>1.5:
                h=m
            else:
                l=m
        ceilings.append(h)
    data.update(port_floor_mm=low, screw_bore_ceilings_mm=ceilings)
    ink,teal,purple,amber = "#143348","#006E66","#734E92","#AB5219"
    def canvas():
        f,ax=plt.subplots(figsize=(7.1,2.33))
        f.subplots_adjust(left=.116,right=.976,bottom=.234,top=.818)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0,pad=5,labelsize=8.5,colors=ink)
        ax.grid(axis="y",linewidth=.55,color="#C6D5DE")
        ax.set_axisbelow(True)
        ax.set_ylabel("Peak current (A)",color=ink,fontsize=9)
        return f,ax
    def save(fig,ax,name,n):
        ax.legend(frameon=False,ncol=n,loc="lower center",bbox_to_anchor=(.5,1.0),fontsize=8.6,labelcolor=ink)
        fig.savefig(folder/name)
        plt.close(fig)
    f,ax=canvas()
    ax.axvspan(low,ceilings[0],color="#D9F1ED")
    for kt,label,col in zip(data["kt"],["RS","McLennan"],[teal,purple]):
        ax.plot(d,peak_current(d,kt),lw=2,label=label,color=col)
        ax.scatter([76,80,84,87],peak_current(np.array([76,80,84,87]),kt),
                   edgecolors="white",color=col,s=32,zorder=5)
    ax.axhline(1.5,color=amber,ls="--",lw=1.3,label="Illustrative 1.5 A bound")
    ax.set(xlim=(74,88),ylim=(1.25,1.91),yticks=[1.3,1.5,1.7,1.9])
    ax.set_xlabel("Working cylinder ID (mm)",fontsize=9,color=ink)
    save(f,ax,"bore29.pdf",3)
    f,ax=canvas()
    ratios=np.linspace(1,12,441)
    for case,col in zip(data["discs"],[teal,purple,amber]):
        a,b=np.array(case.pop("terms")).T
        y=[float(np.max(np.abs(a/g+b*g))/.090) for g in ratios]
        case.update(ratio=ratios.tolist(),worst_current_A=y)
        ax.plot(ratios,y,color=col,label=case["line"].replace(","," L/min, ")+" bpm",lw=1.85)
    ax.axhline(1.5,color=ink,ls="--",lw=1.2)
    ax.text(11.9,1.74,"1.5 A",ha="right",color=ink,fontsize=8)
    ax.set(xlim=(1,12),ylim=(0,11),yticks=[0,1.5,4,6,8,10],xticks=[1,2,4,6,8,10,12])
    ax.set_xlabel("Motor revolutions per disc revolution",fontsize=9,color=ink)
    save(f,ax,"ratio29.pdf",3)
    (folder/"motor29.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    if tex:
        if not shutil.which("pdflatex"):
            raise SystemExit("Plots and JSON ready. Install pdfLaTeX to compile the note.")
        subprocess.run(["pdflatex","-no-shell-escape","-interaction=nonstopmode",
            "-halt-on-error",str(HERE/"PEAR_Motor_29.tex")],cwd=folder,check=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--pdf",action="store_true")
    args=parser.parse_args()
    main(args.output,args.pdf)
