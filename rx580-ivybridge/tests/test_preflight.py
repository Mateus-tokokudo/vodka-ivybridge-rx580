import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import preflight

class TestPreflight(unittest.TestCase):
    def test_missing_dll_is_failure(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "vodka.exe"; exe.touch()
            res = preflight.check(exe=str(exe), ram_gb=20, has_avx2=False)
            self.assertTrue(any(n == "FALHA" and "D3D12Core" in m for n, m in res))

    def test_dll_present_ok_and_polaris_warned(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "vodka.exe"; exe.touch()
            (Path(d) / "D3D12").mkdir(); (Path(d) / "D3D12" / "D3D12Core.dll").touch()
            res = preflight.check(exe=str(exe), ram_gb=32, has_avx2=False)
            self.assertFalse(any(n == "FALHA" for n, _ in res))
            self.assertTrue(any("enhanced barriers" in m for _, m in res))

    def test_profile_valid(self):
        res = preflight.check(ram_gb=32, has_avx2=True)
        self.assertTrue(any(n == "OK" and "perfil" in m for n, m in res))

if __name__ == "__main__":
    unittest.main()
