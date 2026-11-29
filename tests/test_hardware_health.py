import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/infrastructure_ha_monitor'))
from hardware_health import linux_data, normalize, collect_hardware_health, warning
from extended_monitor import ExtendedMonitor
from correlation import correlate

class HardwareHealthTests(unittest.TestCase):
    def test_linux(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'pressure').mkdir()
            (root / 'pressure/cpu').write_text('some avg10=1 avg60=2 avg300=3 total=4\n')
            (root / 'pressure/memory').write_text('full avg60=0.5\n')
            (root / 'meminfo').write_text('SwapTotal: 100 kB\nSwapFree: 75 kB\n')
            result = normalize(linux_data(root))
        self.assertEqual(result['cpu_pressure'], 2)
        self.assertEqual(result['memory_pressure'], .5)
        self.assertEqual(result['swap_usage'], 25)
        self.assertIsNone(result['io_pressure'])
        self.assertIsNone(result['hardware_warning'])

    def test_invalid(self):
        self.assertTrue(all(v is None for v in normalize({'psi_cpu_some_avg60': float('nan'), 'swap_percent': True, 'psi_io_full_avg60': 101}).values()))

    def test_flags(self):
        flags = dict.fromkeys(('rpi_undervoltage','rpi_frequency_capped','rpi_throttled','rpi_soft_temperature_limit'),False)
        self.assertIs(normalize(flags)['hardware_warning'], False)
        flags['rpi_throttled'] = True
        self.assertIs(normalize(flags)['hardware_warning'], True)
        self.assertIsNone(normalize({'rpi_throttled': False})['hardware_warning'])

    @patch('hardware_health.pironman_data', new_callable=AsyncMock)
    def test_pironman(self, fetch):
        fetch.return_value = {'psi_cpu_some_avg60':25}
        result = collect_hardware_health({'provider':'pironman','host':'localhost'})
        self.assertTrue(result['collection_ok'])
        self.assertEqual(warning(result), ['cpu_pressure'])

    @patch('hardware_health.pironman_data', new_callable=AsyncMock)
    def test_old_api(self, fetch):
        fetch.return_value = {'cpu_percent':20}
        result = collect_hardware_health({'provider':'pironman','host':'localhost'})
        self.assertTrue(result['collection_ok'])
        self.assertIsNone(result['hardware_warning'])
        self.assertEqual(warning(result), [])

    @patch('hardware_health.pironman_data', new_callable=AsyncMock)
    def test_failure(self, fetch):
        fetch.side_effect = TimeoutError()
        result = collect_hardware_health({'provider':'pironman','host':'localhost'})
        self.assertFalse(result['collection_ok'])
        self.assertEqual(warning(result), [])

    def test_opt_in(self):
        config = {'gateway':'192.0.2.1'}
        self.assertNotIn('Hardware Health', [t[0] for t in ExtendedMonitor(config).tasks()])
        config['hardware_health'] = {'enabled':True}
        self.assertIn('Hardware Health', [t[0] for t in ExtendedMonitor(config).tasks()])

    def snapshots(self):
        return {n:{'schema_version':1,'node_id':n,'timestamp':100,'status':'healthy','data':{'network':dict.fromkeys(('gateway','google','cloudflare'),True),'cloudflare_edge':{'total':1,'reachable':1}}} for n in ('a','b')}

    def correlate(self, snapshots):
        return correlate(snapshots, {'a':'online','b':'online'}, now=100, nodes=('a','b'))

    def test_correlation(self):
        s = self.snapshots()
        s['a']['data']['hardware_health'] = {'collection_ok':True,'io_pressure':30}
        self.assertEqual(self.correlate(s)['diagnosis'],'possible_host_resource_issue')
        s['a']['data']['hardware_health']['collection_ok'] = False
        self.assertEqual(self.correlate(s)['status'],'healthy')

    def test_network_precedence(self):
        s = self.snapshots()
        for item in s.values():
            item['data']['network']['gateway'] = False
        s['a']['data']['hardware_health'] = {'collection_ok':True,'hardware_warning':True}
        self.assertEqual(self.correlate(s)['diagnosis'],'possible_shared_gateway_issue')

    def test_missing(self):
        self.assertTrue(all(v is None for v in normalize({}).values()))

    def test_no_swap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'meminfo').write_text('SwapTotal: 0 kB\nSwapFree: 0 kB\n')
            self.assertEqual(linux_data(root)['swap_percent'],0)
