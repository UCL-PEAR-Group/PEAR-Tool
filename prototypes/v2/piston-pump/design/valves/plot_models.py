"""Build the offline, interactive figures with Plotly.py 5.20.0.

The HTML includes its own licensed Plotly.js basic v2.30.0 runtime.
Normal rebuilds and checks use only the copy already in the viewer.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import plotly.graph_objects as go
from wave_report import PULSE_CSV

ROOT = Path(__file__).resolve().parent
VIEWER = ROOT.parent / "PEAR_GUI_Review.html"
BEGIN, END = "<!-- BEGIN Python figures -->", "<!-- END Python figures -->"
RUNTIME = '<script id="plotly-basic">'
SHA = "8e16fe579bbff6a705c31bb3885d3a0c9c234cbef6f8b4e0b34d946b5982f2d4"
TEAL, COPPER, INK, GRID = "#006f6c", "#b24c1b", "#14364a", "#dae6ec"


def figure(name, unit, time, series, marks=1, band=True, nonnegative=False):
    """Use a native time axis, straight interpolation and unsmoothed sample data."""
    fig = go.Figure()
    for i, (label, samples, colour) in enumerate(series):
        fig.add_trace(go.Scatter(
            x=time, y=samples, name=label, mode="lines",
            line=dict(color=colour, width=2.3, dash="dash" if i else "solid",
                      shape="linear", simplify=False),
            connectgaps=False,
            hovertemplate="%{y:.4f} " + unit + "<extra>%{fullData.name}</extra>",
            fill="tozeroy" if nonnegative else None, fillcolor="rgba(178,76,27,.12)"
        ))
    fig.update_layout(
        template=None, autosize=True, height=228,
        margin=dict(l=72, r=30, t=45, b=45, pad=2),
        title=dict(text=name, x=.025, xanchor="left", y=.95,
                   font=dict(size=14, color=INK)),
        font=dict(family="Inter, Arial, sans-serif", size=11, color=INK),
        legend=dict(orientation="h", y=1.23, yanchor="top", x=.49,
                    xanchor="center", bgcolor="rgba(0,0,0,0)"),
        showlegend=len(series)>1, hovermode="x unified", dragmode="zoom",
        paper_bgcolor="#f8fbfc", plot_bgcolor="#f8fbfc",
        hoverlabel=dict(bgcolor="white"),
    )
    axis = dict(showgrid=True, gridcolor=GRID, zerolinecolor="#91a6b1",
                showline=True, linecolor="#b7c9d2", nticks=7)
    fig.update_xaxes(**axis, title_text="Elapsed time (ms)", title_standoff=6,
                     range=[time[0], time[-1]], hoverformat=".3f")
    fig.update_yaxes(**axis, title_text=unit, title_standoff=5,
                     rangemode="tozero" if nonnegative or unit=="L/min" else "normal")
    if band:
        fig.add_vrect(x0=400, x1=500, fillcolor="#f6d9ba",
                      opacity=.43, line_width=0, layer="below")
    for _ in range(marks):
        fig.add_vline(x=410, line_color="#946440", line_dash="dot", line_width=1.4)
    return fig


def models():
    series = list(csv.reader(io.StringIO(PULSE_CSV)))[1:]
    t, q, target_q, p, target_p = map(list, zip(*[map(float, row) for row in series]))
    event = [(x,y-z) for x,y,z in zip(t,p,target_p) if 400 <= x <= 500]
    times, residual = map(list, zip(*event))
    pair = lambda y, r: [("Measured",y,TEAL),("Reference",r,COPPER)]
    figs = {
        "Q": figure("Signed flow","L/min",t,pair(q,target_q)),
        "P": figure("Gauge pressure","mmHg",t,pair(p,target_p)),
        "difference": figure("Measured pressure minus reference","mmHg",times,
                             [("Difference",residual,COPPER)],band=False),
        "port": figure("Signed port flow","L/min",[0,1],[("Flow",[0,0],TEAL)],marks=4,band=False),
        "return": figure("Reverse magnitude","L/min",[0,1],[("Reverse",[0,0],COPPER)],
                         marks=4,band=False,nonnegative=True),
    }
    for key, title, unit, labels in [
        ("duty13", "Peak demand", "L/min", ["Cap", "Rear"]),
        ("force13", "Valve force ratio", "×", ["Valve force ratio"]),
    ]:
        series = [(label, [0, 0], colour) for label, colour in zip(labels, (TEAL, COPPER))]
        chart = figure(title, unit, [0, 1], series, band=False)
        chart.update_xaxes(title_text="Cylinder ID (mm)")
        chart.update_yaxes(rangemode="normal")
        chart.update_layout(height=253, margin=dict(t=69))
        chart.update_layout(legend=dict(y=1.19, x=.5))
        figs[key] = chart
    joint = figure("Effective torque limits", "N m", [0, 1],
                   [("Required minimum", [0, 0], TEAL), ("Permitted maximum", [0, 0], COPPER)],
                   band=False)
    joint.update_xaxes(title_text="Peak separating demand per bolt (N)")
    joint.update_layout(height=275, margin=dict(t=78), legend=dict(y=1.17))
    figs["joint15"] = joint
    for key,labels in [("demo16",["Equal","Shift 25 N","Shift 50 N"]),
                       ("contact16",["Entered","Lower bound","Upper bound"])]:
        series = [(label,[0,0],colour) for label,colour in zip(labels,(TEAL,"#546B95",COPPER))]
        chart = figure("Outer land · full-contact reference", "MPa", [0,360], series, marks=0, band=False)
        chart.data[2].line.dash = "dot"
        chart.update_layout(height=295, margin=dict(t=78), legend=dict(y=1.17))
        chart.update_xaxes(title_text="Local angle (degrees)", dtick=45, hoverformat=".0f")
        chart.update_yaxes(zeroline=True,zerolinewidth=1.5,zerolinecolor=INK)
        figs[key]=chart
    series = [(label, [0, 0], colour) for label, colour in [
        ("Through", INK), ("Recessed", COPPER), ("Thicker", "#546B95"), ("Boss", TEAL)]]
    chart = figure("Second moment about the radial axis", "mm⁴", [0, 360], series, marks=0, band=False)
    for trace, dash in zip(chart.data, ["dot", "solid", "dash", "solid"]):
        trace.line.dash = dash
    chart.update_layout(height=307, margin=dict(t=82), legend=dict(y=1.18))
    chart.update_xaxes(title_text="Local angle (degrees)", dtick=45, hoverformat=".1f")
    figs["flex17"] = chart
    series = [(label, [0, 0], colour) for label, colour in [
        ("Six ties", INK), ("Eight ties", TEAL), ("Trial ceiling", COPPER)]]
    chart = figure("Mean tension per tie at constant pressure", "N", [0, 17], series, marks=0, band=False)
    chart.data[1].line.dash = "solid"
    chart.update_layout(height=294, margin=dict(t=82), legend=dict(y=1.18))
    chart.update_xaxes(title_text="Uniform temperature rise (K)", hoverformat=".2f")
    chart.update_yaxes(rangemode="tozero")
    figs["held18"] = chart
    # Grouped floating bars encode actual radial bounds on a shared numeric axis.
    for key, title in [("cap14", "Cap plate"), ("rear14", "Rod plate")]:
        chart = go.Figure()
        for label, colour in [("Inlet", TEAL), ("Outlet", COPPER)]:
            chart.add_trace(go.Bar(name=label, orientation="h", marker_color=colour,
                                   x=[1], base=[0], y=["Depth"], customdata=[[0,1]],
                                   hovertemplate="%{customdata[0]:.4f} – %{customdata[1]:.4f} mm<extra>%{fullData.name}</extra>"))
        chart.update_layout(template=None, title=dict(text=title, x=.03, y=.96, font_size=14),
                            font=dict(size=11, color=INK), barmode="group", bargap=.28,
                            paper_bgcolor="#f8fbfc", plot_bgcolor="#f8fbfc",
                            autosize=True, height=255, margin=dict(l=82,r=18,t=70,b=44),
                            xaxis=dict(title_text="Permitted centre radius (mm)",gridcolor=GRID,rangemode="tozero"),
                            yaxis=dict(autorange="reversed",type="category",automargin=True),
                            legend=dict(orientation="h",x=.5,xanchor="center",y=1.04,yanchor="bottom"))
        figs[key] = chart
    return {key: json.loads(fig.to_json()) for key,fig in figs.items()}


def rebuild(opts):
    if PULSE_CSV not in (ROOT / "wave-panel.js").read_text(encoding="utf-8"):
        raise ValueError("Match the worked-example data in the panel and report")
    old = VIEWER.read_text(encoding="utf-8")
    if opts.runtime:
        # Official basic distribution from plotly.js-basic-dist-min@2.30.0
        # plus the MIT file and plotly-basic-2.30.0.min.js.LICENSE.txt notices.
        lib = Path(opts.runtime).read_bytes().decode()
        notice = "\n".join(Path(p).read_text(encoding="utf-8") for p in opts.notices)
        if not notice or "</script" in notice.lower():
            raise ValueError("Include the runtime licence and dependency notices")
        assets = '<script type="text/plain" id="plotly-notices">'+notice+'</script>\n'+RUNTIME+lib+'</script>'
    else:
        assets = old.split(BEGIN+"\n",1)[1].split('\n<script id="pythonFigures"',1)[0]
        lib = assets.split(RUNTIME,1)[1].split('</script>',1)[0]
    if hashlib.sha256(lib.encode()).hexdigest()!=SHA or '</script' in lib.lower():
        raise ValueError("Check runtime distribution")
    raw = json.dumps(models(), ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
    region = BEGIN+'\n'+assets+'\n<script id="pythonFigures" type="application/json">'+raw+'</script>\n'+END
    if BEGIN in old:
        new = old.split(BEGIN)[0]+region+old.split(END)[1]
    else:
        new = old.replace("<!-- BEGIN valve data -->",region+"\n<!-- BEGIN valve data -->")
    if opts.check:
        if old!=new:
            raise SystemExit("Rebuild the figures with plot_models.py")
        print("Offline figures match Plotly.py and the analytical source data.")
    else:
        VIEWER.write_text(new, encoding="utf-8", newline="\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--runtime")
    parser.add_argument("--notices",nargs="+",default=[])
    rebuild(parser.parse_args())
