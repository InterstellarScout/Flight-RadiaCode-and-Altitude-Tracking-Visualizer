import unittest
from correlate import position,correlate

class CorrelationTest(unittest.TestCase):
    track=([0,10,200],{0:(0,179,30000,400,350),10:(1,-179,31000,420,10),200:(2,-178,32000,400,25)})
    def test_interpolation(self):
        r=position(self.track,5,120)
        self.assertEqual((r['altitude_ft'],r['heading_deg'],r['longitude']),(30500,0,-180))
        self.assertTrue(r['telemetry_interpolated'])
        self.assertEqual(r['vertical_speed_fpm'],6000)
    def test_temperature_is_optional_and_never_interpolated(self):
        events=[(t,'demo',i,dict(date=t,doseRate=1,countRate=2,**extra))
                for i,(t,extra) in enumerate([(0,{'temp':0}),(5,{}),(40,{'temp':-3.5})])]
        config=dict(max_telemetry_gap=120,max_radiation_gap=10,dose_to_usvh={},count_to_cps={})
        rows=correlate('demo',self.track,events,config)
        self.assertEqual([r['temperature_raw'] for r in rows],[0,None,-3.5])
        self.assertNotIn('latitude',rows[-1])

    def test_gap(self):
        self.assertNotIn('latitude',position(self.track,11,120))
        self.assertEqual(position(self.track,200,120)['altitude_ft'],32000)
        self.assertFalse(position(self.track,10,120)['telemetry_interpolated'])
        self.assertFalse(position(self.track,201,120))
    def test_integration(self):
        events=[(t,'a',i,dict(date=t-2,doseRate=2,countRate=3)) for i,t in enumerate([0,5,5,200])]
        c=dict(max_telemetry_gap=120,max_radiation_gap=10,dose_to_usvh={'a':.5},count_to_cps={'a':1})
        rows=correlate('f',self.track,events,c)
        self.assertEqual(len(rows),4)
        self.assertIn('duplicate_time',rows[2]['data_quality'])
        self.assertAlmostEqual(rows[-1]['cumulative_dose_usv'],5/3600)
        self.assertEqual(rows[-1]['clock_offset_seconds'],2)
        c['dose_to_usvh']={}
        self.assertIsNone(correlate('f',self.track,events,c)[-1]['cumulative_dose_usv'])
