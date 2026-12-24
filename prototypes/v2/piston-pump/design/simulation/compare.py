"""Overlay only like-for-like completed motion cases. Output belongs outside both runs."""
import argparse
from pathlib import Path
import numpy as np
from plots import plt, INK, TEAL, COPPER
from run import verify, require, read_json


def compare(screw, disc, output):
    for folder in (screw,disc):
        verify(folder)
        require(not output.resolve().is_relative_to(folder.resolve()),"Keep plots outside verified runs")
    cases = [read_json((folder/"case.json").read_bytes()) for folder in (screw,disc)]
    require([x["drive"] for x in cases]==["screw","disc"],"Supply the screw and then the disc")
    common = lambda c: {k:v for k,v in c.items() if k not in ("drive","disc_ramp")}
    require(common(cases[0])==common(cases[1]),"Use matching bores, lengths, duties and timing")
    f,axes = plt.subplots(2,1,figsize=(8.15,4.25),sharex=True)
    f.subplots_adjust(hspace=.35)
    for folder,col,drive,style in ((screw,TEAL,"TR12×12","-"),(disc,COPPER,"Adjustable disc","--")):
        r = np.genfromtxt(folder/"cycle.csv",names=True,delimiter=",")
        t = r["time_s"]
        for ax,arr in zip(axes,(60000*r["Qout_m3_s"],r["a_m_s2"])):
            ax.plot(t,arr,label=drive,color=col,ls=style,lw=2)
    for ax,label in zip(axes,("Ideal outlet (L/min)","Acceleration (m/s²)")):
        ax.spines[:].set_visible(False)
        ax.grid(axis="y",color="#CBD9E2",lw=.65)
        ax.tick_params(length=0,pad=5,labelsize=9,colors=INK)
        ax.set_ylabel(label,fontsize=10,color=INK)
        ax.set_xlim(0,t[-1])
        if cases[0]["mode"]=="II":
            for i in range(2):
                ax.axvspan((i+cases[0]["move_fraction"])*t[-1]/2,(i+1)*t[-1]/2,color="#E7F0F5",zorder=0)
    axes[0].legend(loc="lower center",bbox_to_anchor=(.5,1),frameon=False,ncol=2,labelcolor=INK)
    axes[1].set_xticks(np.linspace(0,t[-1],7),[f"{x:.3f}" for x in np.linspace(0,t[-1],7)])
    axes[1].set_xlabel("Time from commanded BDC (s)",color=INK)
    with output.open("xb") as dest:
        f.savefig(dest,format="pdf",bbox_inches="tight",pad_inches=.08)
    plt.close(f)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("screw","disc","output"):
        cli.add_argument(name,type=Path)
    opt=cli.parse_args()
    compare(opt.screw,opt.disc,opt.output)
