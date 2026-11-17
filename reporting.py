"""Dependency-free HTML/SVG report primitives. All labels are HTML-escaped."""
from html import escape
from math import isfinite
from pathlib import Path

def chart(series, x, title, unit=""):
    colors=["#2563eb", "#ea580c", "#16a34a", "#9333ea"]
    vals=[float(v) for a in series.values() for v in a if v is not None and isfinite(float(v))]
    if not vals or not x: return "<p>No plottable values</p>"
    lo,hi=min(vals),max(vals)
    if hi==lo: lo-=1; hi+=1
    pad=(hi-lo)*.1; lo-=pad; hi+=pad
    xmin,xmax=min(x),max(x)
    if xmax==xmin: xmax=xmin+1
    sx=lambda t:70+850*(t-xmin)/(xmax-xmin)
    sy=lambda v:245-195*(v-lo)/(hi-lo)
    svg=['<svg viewBox="0 0 960 300" role="img" aria-label="'+escape(title)+'">']
    for i in range(5):
        v=lo+(hi-lo)*i/4; y=sy(v)
        svg.append(f'<line x1="70" x2="920" y1="{y:.2f}" y2="{y:.2f}" stroke="#e2e8f0"/><text x="60" y="{y+4:.2f}" text-anchor="end" fill="#64748b" font-size="12">{v:.3g}</text>')
    for j,(name,arr) in enumerate(series.items()):
        color=colors[j%len(colors)]; part=[]
        for t,v in zip(x,arr):
            if v is None or not isfinite(float(v)):
                if part: svg.append('<polyline fill="none" stroke="'+color+'" stroke-width="2" points="'+' '.join(part)+'"/>'); part=[]
            else: part.append(f'{sx(t):.2f},{sy(v):.2f}')
        if part: svg.append('<polyline fill="none" stroke="'+color+'" stroke-width="2" points="'+' '.join(part)+'"/>')
        svg.append(f'<text x="{80+j*210}" y="25" fill="{color}" font-size="13">{escape(name)}</text>')
    for i in range(5):
        t=xmin+(xmax-xmin)*i/4
        svg.append(f'<text x="{sx(t):.2f}" y="270" fill="#64748b" text-anchor="middle" font-size="12">{t:.3g}</text>')
    svg.append('<text x="930" y="291" text-anchor="end" fill="#64748b" font-size="12">time / s</text></svg>')
    return '<section><h2>'+escape(title)+' <small>'+escape(unit)+'</small></h2>'+''.join(svg)+'</section>'

def table(headers, rows):
    return '<div class="table-scroll"><table><thead><tr>'+''.join('<th>'+escape(str(v))+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def report(path, title, subtitle, cards, content):
    css="""*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:#172337;font-family:Segoe UI,Malgun Gothic,Arial,sans-serif;line-height:1.6}header{background:#132b4f;color:white;padding:40px max(24px,calc((100vw - 1120px)/2))}header p{color:#bdcce0;max-width:900px}h1{font-size:30px;margin:0}main{max-width:1168px;margin:auto;padding:24px}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:24px}.card,section{background:white;border:1px solid #dfe6ef;border-radius:14px;padding:22px;margin-bottom:20px}.card{margin:0}.value{font-size:28px;font-weight:750;color:#1d4ed8}.label,small{color:#64748b;font-size:13px}h2{font-size:19px;margin:0 0 16px}p{margin:8px 0}.table-scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:10px;border-bottom:1px solid #e2e8f0;white-space:nowrap}th{background:#eff6ff}svg{width:100%;height:auto}.note{border-left:4px solid #f59e0b;padding:12px 18px;background:#fffbeb;margin:18px 0}code{background:#eef2f7;padding:2px 5px;border-radius:4px}footer{color:#64748b;font-size:12px;padding:20px 0}"""
    body='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(title)+'</title><style>'+css+'</style></head><body><header><div class="label" style="color:#93c5fd">ENGINEERING PORTFOLIO / REPRODUCIBLE DEMO</div><h1>'+escape(title)+'</h1><p>'+escape(subtitle)+'</p></header><main><div class="cards">'+''.join('<div class="card"><div class="label">'+escape(str(k))+'</div><div class="value">'+escape(str(v))+'</div></div>' for k,v in cards.items())+'</div>'+content+'<footer>공개용 엔지니어링 데모 · 시험 조건과 데이터 출처를 README에서 확인하십시오.</footer></main></body></html>'
    Path(path).write_text(body,encoding="utf-8")
