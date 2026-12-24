"""Draw only persisted solver results. Matplotlib is never a source of model values."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, TEAL, BLUE, COPPER = "#14334B", "#007B70", "#315AB3", "#A84A0C"


def report(folder, c):
    def read(name):
        return np.genfromtxt(folder/(name+".csv"), names=True, delimiter=",")
    def style(ax):
        ax.grid(axis="y", color="#D2DFE5", linewidth=.65)
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, labelsize=9, colors=INK)
    def save(f, name):
        f.savefig(folder/(name+".pdf"), bbox_inches="tight", pad_inches=.10)
        plt.close(f)
    a = read("cycle")
    t = a["time_s"]
    f, axes = plt.subplots(2, 1, figsize=(8.15, 3.95), sharex=True)
    f.subplots_adjust(hspace=.45)
    for ax in axes:
        style(ax)
        ax.set_xlim(0, t[-1])
        if c["mode"] == "II":
            for i in range(2):
                ax.axvspan((i+c["move_fraction"])*t[-1]/2,(i+1)*t[-1]/2,
                           color="#E7F0F5", zorder=0)
    axes[0].plot(t,1000*a["z_m"],lw=2.1,color=INK)
    axes[0].set_ylabel("Mid-plane (mm)",color=INK)
    axes[0].set_title("Mode "+c["mode"]+"   /   "+c["drive"].capitalize()+"   /   "+
                      f'{c["flow_L_min"]:g} L/min at {c["rate_bpm"]:g} bpm',
                      loc="left",fontsize=11,color=INK,fontweight="bold",pad=11)
    axes[1].plot(t,60000*a["Qout_m3_s"],color=TEAL,lw=2.1)
    axes[1].set(xlabel="Time (s)",ylabel="Ideal outlet (L/min)")
    axes[1].set_ylim(0,None)
    axes[1].set_xticks(np.linspace(0,t[-1],7), [f"{x:.3f}" for x in np.linspace(0,t[-1],7)])
    axes[1].xaxis.label.set_color(INK)
    axes[1].yaxis.label.set_color(INK)
    save(f,"motion")
    f, axes = plt.subplots(1, 2, figsize=(8.15, 2.6))
    f.subplots_adjust(wspace=.36)
    for ax,key,label,col in zip(axes,["elastic","pipe"],
            ["Bore displacement  /  radial FEM","Pipe flow  /  finite volumes"],[BLUE,COPPER]):
        r = read(key)
        style(ax)
        ax.set_title(label,color=INK,loc="left",pad=12,fontsize=10,fontweight="bold")
        ax.loglog(r["cells"],r["relative_error"]*100,lw=1.9,marker="o",ms=5,color=col)
        ax.set_xticks(r["cells"],[str(int(x)) for x in r["cells"]])
        ax.minorticks_off()
        ax.set_xlabel("Radial cells",fontsize=9,color=INK)
        ax.set_ylabel("Relative error (%)",fontsize=9,color=INK)
    save(f,"refinement")
