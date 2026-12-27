import ast
import importlib.util
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('haos_run', ROOT / 'haos/run.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class PackageTests(unittest.TestCase):
    def options(self):
        return dict(primary_node='primary', secondary_node='secondary', mqtt_host='broker', mqtt_port=8883, mqtt_username='user', mqtt_password='secret', mqtt_tls=True)

    def test_config(self):
        cfg = module.build_config(self.options())
        self.assertEqual(cfg['correlation_nodes'], ['primary', 'secondary'])
        self.assertTrue(cfg['mqtt']['tls'])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            module.build_config(dict(self.options(), secondary_node='primary'))

    def test_empty_password(self):
        with self.assertRaises(ValueError):
            module.build_config(dict(self.options(), mqtt_password=''))

    def test_source_copy(self):
        for path in (ROOT / 'src').rglob('*.py'):
            self.assertEqual(path.read_bytes(), (ROOT / 'haos' / path.relative_to(ROOT)).read_bytes())

    def test_app_version_uses_config(self):
        self.assertRegex(module.app_version(ROOT / 'haos/config.yaml'),
                         r'^\d+\.\d+\.\d+')
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'config.yaml'
            config.write_text('version: "9.8.7-rc.2"\n')
            self.assertEqual(module.app_version(config), '9.8.7-rc.2')
            config.write_text('version: "invalid"\n')
            with self.assertRaises(ValueError):
                module.app_version(config)

    def test_docker_build_generates_runtime_version(self):
        dockerfile = (ROOT / 'haos/Dockerfile').read_text()
        command = next(line[4:] for line in dockerfile.splitlines()
                       if line.startswith('RUN python -c') and 'app_version' in line)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            shutil.copyfile(ROOT / 'haos/run.py', folder / 'run.py')
            shutil.copyfile(ROOT / 'haos/config.yaml', folder / 'config.yaml')
            subprocess.run(shlex.split(command), cwd=folder, check=True)
            self.assertEqual((folder / 'VERSION').read_text().strip(),
                             module.app_version(ROOT / 'haos/config.yaml'))

    def test_mqtt_discovery_reports_runtime_version(self):
        # Evaluate the actual version assignment and payload expressions without
        # importing services that initialize MQTT clients and persistent state.
        expected = (ROOT / 'VERSION').read_text().strip()
        for filename, count in (('monitor.py', 2), ('correlation_service.py', 1)):
            for runtime in (ROOT, ROOT / 'haos'):
                with self.subTest(filename=filename, runtime=runtime.name):
                    source = runtime / 'src/infrastructure_ha_monitor' / filename
                    tree = ast.parse(source.read_text())
                    assignment = next(node for node in tree.body
                                      if isinstance(node, ast.Assign)
                                      and any(isinstance(target, ast.Name)
                                              and target.id == 'SOFTWARE_VERSION'
                                              for target in node.targets))
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        version = (expected if runtime == ROOT else
                                   module.app_version(ROOT / 'haos/config.yaml'))
                        (root / 'VERSION').write_text(version + '\n')
                        namespace = {'ROOT': root}
                        exec(compile(ast.Module(body=[assignment], type_ignores=[]),
                                     str(source), 'exec'), namespace)
                        values = [value for node in ast.walk(tree)
                                  if isinstance(node, ast.Dict)
                                  for key, value in zip(node.keys, node.values)
                                  if isinstance(key, ast.Constant)
                                  and key.value == 'sw_version']
                        self.assertEqual(len(values), count)
                        for value in values:
                            self.assertEqual(eval(compile(ast.Expression(value),
                                                          str(source), 'eval'),
                                                  namespace), version)
