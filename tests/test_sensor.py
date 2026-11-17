import unittest,tempfile
from pathlib import Path
from sensor import Config,Sample,convert_adc,analyze,load_csv
from app import demo_samples

def sample(t,temp=25,status='OK'):
    raw=round((.5+.01*temp)/5*16383)
    return Sample(t,str(raw),status)

class SensorTests(unittest.TestCase):
    def test_tmp36_conversion(self):
        temp,status=convert_adc('2457',Config())
        self.assertEqual(status,'OK');self.assertAlmostEqual(temp,25,delta=.02)
    def test_out_of_range_or_malformed_readings(self):
        for raw in ['bad','nan','0','-1','16384','1.1']:
            self.assertIsNone(convert_adc(raw,Config())[0])
    def test_trip_requires_continuous_time(self):
        rows,s=analyze([sample(0,40),sample(1,40),sample(2,25),sample(3,40),sample(4,40),sample(5,40),sample(6,40)],Config())
        self.assertFalse(rows[5]['alarm_high']);self.assertTrue(rows[6]['alarm_high'])
        self.assertEqual(s['events'][0]['time_s'],6)
    def test_recovery_hysteresis(self):
        samples=[sample(t,40) for t in range(4)]
        samples += [sample(4,34),sample(5,32),sample(6,32),sample(7,32),sample(8,32),sample(9,32),sample(10,32)]
        rows,s=analyze(samples,Config());self.assertTrue(rows[-2]['alarm_high']);self.assertFalse(rows[-1]['alarm_high'])
    def test_gap_restarts_pending_debounce(self):
        rows,s=analyze([sample(0,40),sample(1,40),sample(10,40),sample(11,40),sample(12,40),sample(13,40)],Config())
        self.assertEqual(s['gap_events'],1);self.assertFalse(rows[4]['alarm_high']);self.assertTrue(rows[5]['alarm_high'])
    def test_invalid_sensor_does_not_clear_latched_alarm(self):
        samples=[sample(t,40) for t in range(4)]+[Sample(4,'0','SENSOR_RANGE_ERROR'),sample(5,32),sample(6,32),sample(7,32),sample(8,32),sample(9,32),sample(10,32)]
        rows,s=analyze(samples,Config());self.assertTrue(rows[4]['alarm_high']);self.assertEqual(rows[4]['state'],'SENSOR_INVALID')
        self.assertFalse(rows[-1]['alarm_high']);self.assertEqual(s['invalid_samples'],1)
    def test_invalid_timestamps_and_configuration(self):
        for time in [0,-1,float('nan')]:
            with self.assertRaises(ValueError):analyze([sample(0),sample(time)],Config())
        with self.assertRaises(ValueError):Config(high_c=30,release_c=35).validate()
        with self.assertRaises(ValueError):Config(adc_bits=14.5).validate()
        with self.assertRaises(ValueError):Config(vref_v=0).validate()
    def test_demo_has_known_injected_events(self):
        rows,s=analyze(demo_samples(),Config())
        self.assertEqual(s['samples'],294);self.assertEqual(s['invalid_samples'],6);self.assertEqual(s['gap_events'],1)
        self.assertEqual(s['high_assertions'],2);self.assertEqual(s['high_clearances'],2)
    def test_csv_schema_and_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input.csv';p.write_text('\ufefftime_s,raw_adc,temp_c,status\n0,2457,25.0,OK\n',encoding='utf-8')
            self.assertEqual(len(load_csv(p)),1)
            p.write_text('time_s,temp_c\n0,25\n',encoding='utf-8')
            with self.assertRaises(ValueError):load_csv(p)
if __name__=='__main__':unittest.main()
