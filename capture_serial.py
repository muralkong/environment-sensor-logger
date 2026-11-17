"""Read the supplied firmware's serial output to CSV. Never sends control bytes."""
import argparse,csv,math,time
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',required=True,help='e.g. COM5 or /dev/ttyACM0')
    p.add_argument('--baud',type=int,default=115200)
    p.add_argument('--seconds',type=float,default=60)
    p.add_argument('--output',type=Path,default=Path('captured.csv'))
    a=p.parse_args()
    if not math.isfinite(a.seconds) or not 0<a.seconds<=86400:p.error('--seconds must be in (0,86400]')
    try:import serial
    except ImportError:p.error('Install optional hardware support: python -m pip install -r requirements-hardware.txt')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    rows=0;rejected=0;previous=None
    try:
        # Opening USB serial may reset a board; any reset later in the same capture is rejected.
        with serial.Serial(a.port,a.baud,timeout=1) as device,a.output.open('w',encoding='utf-8',newline='') as f:
            writer=csv.writer(f);writer.writerow(['time_s','raw_adc','temp_c','status'])
            deadline=time.monotonic()+a.seconds
            while time.monotonic()<deadline:
                raw=device.readline()
                if not raw:continue
                try:
                    line=raw.decode('ascii').strip()
                    if line.startswith('time_s,'):continue
                    values=next(csv.reader([line]))
                    if len(values)!=4:raise ValueError('Expected four columns')
                    stamp=float(values[0]);adc=int(values[1]);temperature=float(values[2])
                    if not math.isfinite(stamp) or stamp<0 or not math.isfinite(temperature):raise ValueError('Non-finite value')
                    if previous is not None and stamp<=previous:
                        p.exit(2,'Device time reset/reversed. Capture stopped; start a new file after board reset.\n')
                    previous=stamp;writer.writerow(values);rows+=1;f.flush()
                except (ValueError,UnicodeDecodeError,StopIteration):rejected+=1
    except (OSError,serial.SerialException) as e:p.exit(2,f'Serial capture failed: {e}\n')
    if not rows:p.exit(2,'No valid rows captured. Check port, baud and firmware.\n')
    print(f'Saved {rows} rows to {a.output.resolve()}; rejected lines: {rejected}')
    print(f'Analyze with: python app.py --input "{a.output}" --output output')
if __name__=='__main__':main()
