"""Dependency-free SVG comparison from saved 08-1 CSV; no simulation is rerun."""
import csv
from pathlib import Path
from html import escape

ROOT = Path("output/locomotion08_1")
OFF = ROOT / "reproduction/drive5_feedback_off"
ON = ROOT / "reproduction/drive5_feedback_on"
WAVE = ROOT / "body_wave/wave_A0.20_f0.5_n1.0"
OUT = ROOT / "comparison.svg"


def rows(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def points(data, xkey, ykey):
    return [(float(row[xkey]), float(row[ykey])) for row in data]


def polyline(data, bounds, color, width=2):
    x0, y0, x1, y1, xmin, xmax, ymin, ymax = bounds
    xy = " ".join(f"{x0+(x-xmin)/(xmax-xmin)*(x1-x0):.2f},{y1-(y-ymin)/(ymax-ymin)*(y1-y0):.2f}" for x, y in data)
    return f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def panel(title, box, xlabel, ylabel, xmin, xmax, ymin, ymax):
    x0, y0, x1, y1 = box
    s = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="white" stroke="#777"/>',
         f'<text x="{x0}" y="{y0-14}" font-size="18" font-weight="bold">{escape(title)}</text>',
         f'<text x="{(x0+x1)/2}" y="{y1+28}" text-anchor="middle" font-size="14">{escape(xlabel)}</text>',
         f'<text x="{x0-6}" y="{y0+8}" text-anchor="end" font-size="13">{ymax:.3g}</text>',
         f'<text x="{x0-6}" y="{y1}" text-anchor="end" font-size="13">{ymin:.3g}</text>',
         f'<text x="{x0}" y="{y1+16}" font-size="13">{xmin:.3g}</text>',
         f'<text x="{x1}" y="{y1+16}" text-anchor="end" font-size="13">{xmax:.3g}</text>',
         f'<text x="{x0-14}" y="{(y0+y1)/2}" text-anchor="middle" font-size="13" transform="rotate(-90 {x0-14} {(y0+y1)/2})">{escape(ylabel)}</text>']
    return s, (x0, y0, x1, y1, xmin, xmax, ymin, ymax)


def com(directory):
    groups = {}
    for row in rows(directory / "body_centers.csv"):
        t = float(row["time_s"])
        xy = groups.setdefault(t, [0., 0., 0])
        xy[0] += float(row["x"])
        xy[1] += float(row["y"])
        xy[2] += 1
    return [(x/n, y/n) for t, (x, y, n) in sorted(groups.items())]


def main():
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1250" height="980" viewBox="0 0 1250 980">',
           '<rect width="1250" height="980" fill="#f7f7f7"/>',
           '<text x="90" y="38" font-size="25" font-weight="bold">08-1: neural baseline and external body-wave diagnostic</text>']
    v_off = points(rows(OFF / "voltage_mV.csv"), "time_s", "AVBL")
    v_on = points(rows(ON / "voltage_mV.csv"), "time_s", "AVBL")
    vmin = min(y for _, y in v_off+v_on); vmax = max(y for _, y in v_off+v_on); pad = max((vmax-vmin)*.07, .001)
    section, bound = panel("AVBL voltage: 5 pA drive", (90, 85, 570, 390), "time (s)", "mV", 0, 20, vmin-pad, vmax+pad)
    svg += section + [polyline(v_off, bound, "#205493"), polyline(v_on, bound, "#d24e39"),
                      '<text x="100" y="112" fill="#205493">feedback OFF</text><text x="245" y="112" fill="#d24e39">feedback ON</text>']
    def maxforce(directory):
        return [(float(r["time_s"]), max(float(v) for k, v in r.items() if k != "time_s")) for r in rows(directory / "muscle_force_native.csv")]
    f_off=maxforce(OFF);f_on=maxforce(ON)
    fmax=max(v for _,v in f_off+f_on)
    section,bound=panel("Maximum muscle force across 48 channels",(690,85,1170,390),"time (s)","native force",0,20,0,fmax*1.08)
    svg+=section+[polyline(f_off,bound,"#205493"),polyline(f_on,bound,"#d24e39")]
    kdata=rows(WAVE/"body_curvature.csv")
    kkeys=[k for k in kdata[0] if k.startswith("K_")]
    kvals=[[float(r[k]) for k in kkeys] for r in kdata]
    kmax=max(abs(v) for row in kvals for v in row)
    section,bound=panel("External wave: body curvature K",(90,500,570,805),"time (s)","head to tail segment",0,20,0,23)
    svg+=section
    x0,y0,x1,y1,*_=bound
    for ti,row in enumerate(kvals):
        x=x0+ti*(x1-x0)/len(kvals);width=(x1-x0)/len(kvals)+.1
        for j,v in enumerate(row):
            intensity=min(1,abs(v)/kmax)
            if v>=0: color=f'rgb({int(255-intensity*40)},{int(255-intensity*205)},{int(255-intensity*205)})'
            else: color=f'rgb({int(255-intensity*205)},{int(255-intensity*175)},{int(255-intensity*35)})'
            y=y0+j*(y1-y0)/23
            svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{(y1-y0)/23+.1:.2f}" fill="{color}"/>')
    svg.append(f'<text x="90" y="840" font-size="13">red = dorsal sign; blue = ventral sign; |K|max = {kmax:.3g}</text>')
    baseline=com(OFF);wave=com(WAVE)
    xmin=min(x for x,y in baseline+wave);xmax=max(x for x,y in baseline+wave);ymin=min(y for x,y in baseline+wave);ymax=max(y for x,y in baseline+wave)
    section,bound=panel("Center of mass trajectory",(690,500,1170,805),"COM x (native)","COM y (native)",xmin,xmax,ymin,ymax)
    svg+=section+[polyline(baseline,bound,"#205493",3),polyline(wave,bound,"#d24e39",3),
                   '<text x="700" y="535" fill="#205493">5 pA feedback OFF</text><text x="890" y="535" fill="#d24e39">external muscle wave</text>']
    svg.append('<text x="90" y="925" font-size="15">External-wave motion is a body-only diagnostic; it does not verify neural baseline locomotion.</text>')
    svg.append('</svg>')
    OUT.write_text("\n".join(svg)+"\n")
    print(OUT)

if __name__ == "__main__":main()
