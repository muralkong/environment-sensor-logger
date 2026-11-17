"""Analyze TMP36/UNO R4 CSV logs or a deterministic synthetic sensor scenario."""
import argparse,csv,json,math
from dataclasses import asdict
from pathlib import Path
from sensor import Config,Sample,load_csv,analyze
from reporting import report,chart,table

def demo_samples():
    rows=[]
    for t in range(301):
        if 220<=t<227:continue
        temp=26+math.sin(t/12)*.35
        if 60<=t<100:temp=26+(t-60)*.4
        elif 100<=t<120:temp=42
        elif 120<=t<160:temp=42-(t-120)*.4
        elif 235<=t<250:temp=38
        raw=round((.5+.01*temp)/5*16383);status='OK'
        if 180<=t<186:raw=0;status='SENSOR_RANGE_ERROR'
        rows.append(Sample(float(t),str(raw),status))
    return rows

def run(samples,config,output,source):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    rows,summary=analyze(samples,config);summary['data_source']=source;summary['config']=asdict(config)
    with (output/'samples.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['time_s','raw_adc','status']);w.writeheader();w.writerows(asdict(s) for s in samples)
    with (output/'analyzed.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (output/'results.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    # Include a null point inside a missing-time interval, so charts do not interpolate across loss.
    x=[];temp=[];hi=[];prev=None
    for r in rows:
        if r['gap_before']:
            x.append((prev+r['time_s'])/2);temp.append(None);hi.append(None)
        x.append(r['time_s']);temp.append(r['temperature_c']);hi.append(int(r['alarm_high']));prev=r['time_s']
    content='<section><h2>온도 측정과 상태 판단</h2><p>V = ADC × Vref / (2^bits − 1), T = (V − 0.500) / 0.010. 실제 ADC 기준전압과 센서 편차에 대한 교정은 별도입니다.</p><p>고온은 설정 온도 이상이 연속 관찰된 후 활성화되고, 복귀 온도 이하가 일정 시간 유지되어야 해제됩니다. 센서 오류나 데이터 공백은 대기 타이머를 초기화하며 이미 발생한 경보를 자동 해제하지 않습니다.</p><div class="note">데모 데이터는 합성값입니다. 데이터 공백은 다음 샘플 수신 시 이전 시간과 비교해 탐지합니다. 이 분석 보고서는 데이터가 전혀 도착하지 않는 동안 실시간으로 경보를 발생시키는 watchdog이 아닙니다.</div></section>'
    content+=chart({'TMP36 temperature':temp,'high threshold':[config.high_c]*len(x),'release threshold':[config.release_c]*len(x)},x,'온도 추이','°C')
    content+=chart({'high alarm':hi},x,'고온 경보 상태','0 / 1')
    content+='<section><h2>경보 및 공백 이력</h2>'+table(['시각 / s','이벤트','상세'],[(e['time_s'],e['event'],e['detail']) for e in summary['events']])+'</section>'
    invalid=[r for r in rows if r['temperature_c'] is None]
    content+='<section><h2>센서 오류 샘플</h2>'+table(['시각 / s','ADC 코드','상태'],[(r['time_s'],r['raw_adc'],r['sensor_status']) for r in invalid])+'</section>'
    report(output/'report.html','환경센서 데이터 로거','TMP36 아날로그 온도 센서 + UNO R4 / '+source,{'전체 샘플':summary['samples'],'센서 오류':summary['invalid_samples'],'시간 공백':summary['gap_events'],'고온 경보':summary['high_assertions']},content)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--demo',action='store_true',help='Use deterministic synthetic ADC log (default)')
    p.add_argument('--input',type=Path,help='Input CSV: time_s,raw_adc,status')
    p.add_argument('--config',type=Path,help='JSON parameters overriding Config defaults')
    p.add_argument('--output',type=Path,default=Path('output'));a=p.parse_args()
    try:
        cfg=Config(**json.loads(a.config.read_text(encoding='utf-8'))) if a.config else Config();cfg.validate()
        s=run(load_csv(a.input) if a.input else demo_samples(),cfg,a.output,'사용자 CSV: '+a.input.name if a.input else '합성 ADC 데이터 / 온도 상승·센서 오류·누락 주입')
    except (ValueError,TypeError,OSError,json.JSONDecodeError) as e:p.error(str(e))
    print(f'Report: {(a.output/"report.html").resolve()}');print(f'Samples={s["samples"]}, invalid={s["invalid_samples"]}, gaps={s["gap_events"]}, high alarms={s["high_assertions"]}')
if __name__=='__main__':main()
