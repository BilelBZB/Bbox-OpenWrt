import unittest
from radio import assess
class Radio(unittest.TestCase):
    def setUp(self):
        self.plan=dict(ssid='synthetic',band='6g',role='wds',width=320,channel=31,security='sae',pmf=True,features=['mlo'])
    def test_unknown(self):
        r=assess(self.plan,{})
        self.assertFalse(r['activation_enabled'])
        self.assertTrue({'station','peer-mlo','ap-four-address','calibration','peer-320','regulatory-channel'}<=set(r['blocked_by']))
    def test_bad_request(self):
        r=assess(dict(self.plan,band='5g',start='28:00',ssid='é'*18,wps=True,security='open'),{})
        self.assertTrue({'width','schedule','ssid','automatic-enrollment','sae-pmf'}<=set(r['blocked_by']))
    def test_separate_mesh(self):
        self.assertIn('controller',assess(dict(self.plan,role='easymesh'),{})['blocked_by'])
        self.assertIn('mesh-peer',assess(dict(self.plan,role='mesh11s'),{})['blocked_by'])
    def test_even_synthetic_proofs_never_enable(self):
        proof={k:True for k in assess(self.plan,{})['blocked_by']}
        proof['permitted_combinations']=[['6g',31,320]]
        self.assertEqual(assess(self.plan,proof),dict(blocked_by=[],activation_enabled=False,flash_allowed=False))
