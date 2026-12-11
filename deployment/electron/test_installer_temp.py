"""Compile the real bootstrap and reproduce denied TEMP using NTFS ACLs.

The native Inno probe exits during InitializeSetup; it installs no application,
changes no registry entries, and uses only private test directories.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from installer_bootstrap import compile_launcher

HERE = Path(__file__).resolve().parent


@unittest.skipUnless(os.name == 'nt', 'Windows installer')
class InstallerTempTests(unittest.TestCase):
    def test_actual_inno_engine_with_denied_temp_and_unicode_paths(self):
        # Keep the engine's {tmp} path below Win32's legacy path limit even
        # when the source checkout itself is nested several directories deep.
        scratch = Path(os.environ['LOCALAPPDATA']) / 'EnglishLearningInstallerTests'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='temp-fix-test-', dir=scratch) as folder:
            root = Path(folder).resolve()
            self.assertTrue(root.is_relative_to(scratch.resolve()))
            iscc = Path(os.environ['LOCALAPPDATA']) / 'Programs/Inno Setup 6/ISCC.exe'
            subprocess.run([str(iscc), '/Q', '/O' + str(root), str(HERE / 'installer/TempProbe.iss')], check=True, timeout=45)
            compile_launcher('core.exe', hashlib.sha256(b'fixture').hexdigest(), ['core-1.bin'], root / 'launcher.exe', root)
            csc = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
            harness = root / 'tests.exe'
            subprocess.run([str(csc), '/nologo', '/platform:x64', '/main:TempFixTests',
                '/reference:System.Windows.Forms.dll', '/out:' + str(harness),
                str(root / 'SetupBootstrap.generated.cs'), str(HERE / 'installer/TempFixTests.cs')], check=True, timeout=30)
            result = subprocess.run([str(harness), str(root), str(root / 'temp-probe.exe')],
                capture_output=True, text=True, encoding='utf-8', timeout=45)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout.count('PASS:'), 3, result.stdout)
            print(result.stdout.strip())

    def test_manifest_filenames_cannot_inject_csharp_or_paths(self):
        for name in ['../setup.exe', 'bad"name.exe', 'folder/setup.exe']:
            with self.assertRaises(ValueError):
                compile_launcher(name, 'a' * 64, ['data.bin'], HERE / 'unused.exe', HERE)


if __name__ == '__main__':
    unittest.main()
