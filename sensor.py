"""TMP36 conversion and timestamp-aware alarm logic, using only stdlib."""
from dataclasses import dataclass
import csv, math
from pathlib import Path

@dataclass(frozen=True)
class Config:
    vref_v: float = 5.0
    adc_bits: int = 14
    high_c: float = 35.0
    release_c: float = 33.0
    trip_delay_s: float = 3.0
    recovery_delay_s: float = 5.0
    gap_threshold_s: float = 2.5
    valid_min_c: float = -40.0
    valid_max_c: float = 125.0
    def validate(self):
        vals=(self.vref_v,self.high_c,self.release_c,self.trip_delay_s,self.recovery_delay_s,self.gap_threshold_s,self.valid_min_c,self.valid_max_c)
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in vals):raise ValueError('Configuration must contain finite numbers')
        if not isinstance(self.adc_bits,int) or not 8<=self.adc_bits<=16:raise ValueError('ADC bits must be an integer from 8 to 16')
        if self.vref_v<=0 or self.high_c<=self.release_c or self.valid_max_c<=self.valid_min_c:raise ValueError('Invalid reference or thresholds')
        if min(self.trip_delay_s,self.recovery_delay_s)<0 or self.gap_threshold_s<=0:raise ValueError('Invalid timing')
        return self

@dataclass(frozen=True)
class Sample:
    time_s: float
    raw_adc: str
    status: str = 'OK'

def convert_adc(raw_adc,config):
    try:
        raw=int(raw_adc)
        if str(raw)!=str(raw_adc).strip():raise ValueError('integer ADC code required')
    except (ValueError,TypeError):return None,'ADC_PARSE_ERROR'
    max_code=(1<<config.adc_bits)-1
    if not 0<=raw<=max_code:return None,'ADC_RANGE_ERROR'
    volts=raw*config.vref_v/max_code
    temp=(volts-.5)/.01
    if not config.valid_min_c<=temp<=config.valid_max_c:return None,'SENSOR_RANGE_ERROR'
    return temp,'OK'

def load_csv(path):
    samples=[]
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f)
        if not r.fieldnames or not {'time_s','raw_adc','status'}.issubset(r.fieldnames):raise ValueError('CSV requires time_s,raw_adc,status')
        for n,row in enumerate(r,2):
            try:samples.append(Sample(float(row['time_s']),row['raw_adc'],row['status']))
            except (ValueError,TypeError) as e:raise ValueError(f'Line {n}: invalid timestamp') from e
    if not samples:raise ValueError('CSV is empty')
    return samples

def analyze(samples,config):
    config.validate();previous=None;high=False;trip_since=None;recover_since=None;rows=[];events=[]
    for s in samples:
        t=s.time_s
        if not math.isfinite(t) or t<0 or (previous is not None and t<=previous):raise ValueError('Timestamps must be finite, nonnegative and strictly increasing')
        gap=previous is not None and t-previous>config.gap_threshold_s
        if gap:events.append({'time_s':t,'event':'GAP_BEFORE_SAMPLE','detail':f'{t-previous:.3f} s since preceding sample'})
        previous=t
        temp,status=convert_adc(s.raw_adc,config)
        if s.status!='OK':temp=None;status=s.status or 'MISSING_STATUS'
        valid=temp is not None
        was_high=high
        if gap or not valid:trip_since=None;recover_since=None
        if valid:
            if high:
                if temp<=config.release_c:
                    if recover_since is None:recover_since=t
                    if t-recover_since>=config.recovery_delay_s-1e-9:high=False;recover_since=None
                else:recover_since=None
            else:
                if temp>=config.high_c:
                    if trip_since is None:trip_since=t
                    if t-trip_since>=config.trip_delay_s-1e-9:high=True;trip_since=None
                else:trip_since=None
        if was_high!=high:events.append({'time_s':t,'event':'HIGH_ASSERTED' if high else 'HIGH_CLEARED','detail':f'{temp:.3f} degC'})
        state='SENSOR_INVALID' if not valid else ('HIGH_TEMPERATURE' if high else 'NORMAL')
        rows.append({'time_s':t,'raw_adc':s.raw_adc,'temperature_c':temp,'sensor_status':status,'alarm_high':high,'gap_before':gap,'state':state})
    if not rows:raise ValueError('No samples')
    validtemps=[r['temperature_c'] for r in rows if r['temperature_c'] is not None]
    summary={'samples':len(rows),'valid_samples':len(validtemps),'invalid_samples':len(rows)-len(validtemps),
             'gap_events':sum(r['gap_before'] for r in rows),'high_assertions':sum(e['event']=='HIGH_ASSERTED' for e in events),
             'high_clearances':sum(e['event']=='HIGH_CLEARED' for e in events),'maximum_c':max(validtemps) if validtemps else None,
             'minimum_c':min(validtemps) if validtemps else None,'events':events}
    return rows,summary
